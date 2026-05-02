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
