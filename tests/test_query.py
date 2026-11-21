from srv.db.query import Query, raw


def sql(q):
    return q.to_sql()


def test_basic_select():
    s, p = sql(Query("plates").where("state", "CA").where("score", ">", 3).order_by("-id").limit(10))
    assert s == 'SELECT * FROM "plates" WHERE "state" = %s AND "score" > %s ORDER BY "id" DESC LIMIT 10'
    assert p == ["CA", 3]


def test_nested_and_or():
    q = Query("plates").where("a", 1).where(lambda w: w.where("b", 2).or_where("c", 3))
    s, p = sql(q)
    assert s.endswith('WHERE "a" = %s AND ("b" = %s OR "c" = %s)')
    assert p == [1, 2, 3]


def test_where_in_uses_any():
    s, p = sql(Query("t").where_in("id", [1, 2]))
    assert '"id" = ANY(%s)' in s and p == [[1, 2]]
    s, _ = sql(Query("t").where_in("id", []))
    assert "FALSE" in s


def test_null_shortcuts():
    assert "IS NULL" in str(Query("t").where("x", None))
    assert "IS NOT NULL" in str(Query("t").where("x", "!=", None))


def test_join_and_group():
    q = (
        Query("plates")
        .select("plates.state", raw("count(*) AS n"))
        .left_join("states", "states.code", "plates.state")
        .group_by("plates.state")
        .having("count(*) > %s", 5)
    )
    s, p = sql(q)
    assert 'LEFT JOIN "states" ON "states"."code" = "plates"."state"' in s
    assert s.endswith("HAVING count(*) > %s") and p == [5]


def test_search_and_like():
    s, p = sql(Query("plates").where_search("search", "big cat").where_like("text", "50%_off"))
    assert "websearch_to_tsquery" in s
    assert p[-1] == "%50\\%\\_off%"


def test_clone_is_independent():
    base = Query("t").where("a", 1)
    a = base.clone().where("b", 2)
    assert "b" not in str(base) and '"b"' in str(a)


def test_distinct_on_and_cte():
    q = Query("x").with_cte("x", Query("plates").where("y", 1)).distinct("state").order_by("state")
    s, p = sql(q)
    assert s.startswith('WITH "x" AS (SELECT * FROM "plates" WHERE "y" = %s) SELECT DISTINCT ON ("state")')
    assert p == [1]


def test_bad_operator():
    import pytest
    with pytest.raises(ValueError):
        Query("t").where("a", "; drop", 1)


def test_paginator_page_window():
    from srv.db.query import Paginator
    p = Paginator(list(range(15)), 300, 10, 15)
    assert p.last_page == 20
    assert p.pages() == [1, None, 8, 9, 10, 11, 12, None, 20]
    assert (p.first_item, p.last_item) == (136, 150)
    # a single missing page gets filled in instead of shown as a gap
    assert Paginator([], 60, 4, 15).pages() == [1, 2, 3, 4]
    d = Paginator(["a"], 1, 1, 15).to_dict()
    assert d["pages"] == [1] and d["from"] == 1 and d["to"] == 1


def test_paginate_a_list():
    from srv.db.query import Paginator
    p = Paginator.from_list("abcdefg", page=3, per_page=3)
    assert p.items == ["g"] and p.total == 7 and p.last_page == 3


def test_request_paginate_clamps_input():
    from srv.http.request import Request
    r = Request({"REQUEST_METHOD": "GET", "QUERY_STRING": "page=-4&per_page=9999"})
    p = r.paginate(list(range(250)), per_page=10, max_per_page=50)
    assert p.page == 1 and p.per_page == 50 and len(p) == 50
    r = Request({"REQUEST_METHOD": "GET", "QUERY_STRING": "page=abc"})
    assert r.paginate(list(range(5))).page == 1


def test_or_where_cannot_escape_fixed_conditions():
    q = Query("posts").fixed_where("user_id", 1).where("a", 1).or_where("b", 2)
    sql, params = q.to_sql()
    assert '"user_id" = %s AND ("a" = %s OR "b" = %s)' in sql and params == [1, 1, 2]


def test_cache_hands_out_copies():
    from srv import cache
    v = cache.put("copytest", {"a": [1]}, 60)
    v["a"].append(2)
    got = cache.get("copytest")
    got["a"].append(3)
    assert cache.get("copytest") == {"a": [1]}


def test_alias_any_case_and_guards():
    import pytest
    from srv.db.query import _col
    assert _col("name As n") == '"name" AS "n"'
    with pytest.raises(ValueError):
        Query("t").where("a", 1).limit(1).update({"a": 2})
    with pytest.raises(ValueError):
        Query("t")._insert_sql([{"a": 1}, {"b": 2}])
