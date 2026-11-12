import pytest

from srv.db import BelongsTo, BelongsToMany, HasMany, Model, ModelNotFound, Schema, table, transaction


@pytest.fixture(scope="module", autouse=True)
def schema(app):
    s = Schema()
    for t in ("tag_widget", "widgets", "makers", "tags"):
        s.drop(t, cascade=True)
    with s.create("makers") as t:
        t.id()
        t.text("name")
        t.timestamps()
    with s.create("widgets") as t:
        t.id()
        t.foreign_id("maker_id").cascade()
        t.text("name").trigram()
        t.jsonb("meta").default({})
        t.integer("stock").default(0)
        t.tsvector("search").generated("to_tsvector('simple', name)").gin()
        t.timestamps()
        t.soft_deletes()
    with s.create("tags") as t:
        t.id()
        t.text("name")
        t.timestamps()
    with s.create("tag_widget") as t:
        t.foreign_id("tag_id").cascade()
        t.foreign_id("widget_id").cascade()
        t.primary(["tag_id", "widget_id"])


class Maker(Model):
    guarded = ("id",)
    widgets = HasMany("Widget")

    def scope_named(cls, q, name):
        return q.where("name", name)


class Widget(Model):
    guarded = ("id",)
    soft_deletes = True
    casts = {"meta": "json", "stock": "int"}
    hidden = ["search"]
    maker = BelongsTo("Maker")
    tags = BelongsToMany("Tag")


class Tag(Model):
    guarded = ("id",)
    widgets = BelongsToMany("Widget")


def make():
    m = Maker.create(name="acme")
    ws = [Widget.create(maker_id=m.id, name=f"rocket skate {i}", meta={"n": i}, stock=i) for i in range(3)]
    return m, ws


def test_create_and_find():
    m, ws = make()
    assert m.id and m.exists and m.created_at
    assert Widget.find(ws[0].id).meta == {"n": 0}
    with pytest.raises(ModelNotFound):
        Widget.find_or_fail(9999)


def test_table_name_inferred():
    assert Widget.table == "widgets"
    assert Maker.table == "makers"


def test_dirty_tracking_and_update():
    _, ws = make()
    w = ws[0]
    assert not w.is_dirty()
    w.name = "new name"
    assert w.is_dirty("name")
    w.save()
    assert not w.is_dirty()
    assert Widget.find(w.id).name == "new name"


def test_relations_lazy_and_eager():
    m, ws = make()
    assert len(m.widgets) == 3
    assert ws[0].maker.name == "acme"
    rows = Widget.with_("maker").get()
    assert all("maker" in w._relations for w in rows)
    makers = Maker.with_("widgets", widgets=lambda q: q.where("stock", ">", 0)).get()
    assert len(makers[0].widgets) == 2


def test_with_count_and_scope():
    make()
    m = Maker.named("acme").with_count("widgets").first()
    assert m.widgets_count == 3


def test_belongs_to_many():
    _, ws = make()
    t1, t2 = Tag.create(name="fast"), Tag.create(name="red")
    Widget.tags.attach(ws[0], [t1.id, t2.id])
    assert {t.name for t in Widget.find(ws[0].id).tags} == {"fast", "red"}
    assert [w.id for w in Tag.with_("widgets").find(t1.id).widgets] == [ws[0].id]
    Widget.tags.sync(ws[0], [t2.id])
    assert [t.name for t in Widget.find(ws[0].id).tags] == ["red"]


def test_soft_deletes():
    _, ws = make()
    ws[0].delete()
    assert Widget.count() == 2
    assert Widget.with_trashed().count() == 3
    assert Widget.only_trashed().count() == 1
    Widget.with_trashed().find(ws[0].id).restore()
    assert Widget.count() == 3


def test_search_and_paginate():
    make()
    assert Widget.where_search("search", "rocket").count() == 3
    page = Widget.latest("id").paginate(1, 2)
    assert page.total == 3 and page.last_page == 2 and len(page) == 2
    assert "search" not in page.items[0].to_dict()


def test_increment_and_upsert():
    m, ws = make()
    ws[1].increment("stock", 5)
    assert ws[1].stock == 6
    table("widgets").upsert({"id": ws[1].id, "maker_id": m.id, "name": "upserted"}, conflict="id", update=["name"])
    assert Widget.find(ws[1].id).name == "upserted"


def test_transaction_rollback():
    with pytest.raises(RuntimeError):
        with transaction():
            Maker.create(name="ghost")
            raise RuntimeError
    assert Maker.where("name", "ghost").count() == 0


def test_chunk_keyset():
    m, _ = make()
    Widget.insert_many({"maker_id": m.id, "name": f"bulk {i}"} for i in range(25))
    assert sum(len(c) for c in Widget.query().chunk(10)) == 28


def test_mass_assignment():
    class Locked(Model):
        table = "makers"
        fillable = ["name"]
    m = Locked(name="ok", id=999)
    assert m.get("id") is None

    class Default(Model):
        table = "makers"
    assert Default(name="x").get("name") is None
    assert Maker(_attributes={"x": 1}).get("x") is None


def test_where_value_is_never_an_operator():
    make()
    assert Maker.where("name", "!=").count() == 0
    assert Widget.where("name", "<>").first() is None


def test_soft_delete_scope_survives_or_where():
    _, ws = make()
    ws[0].delete()
    assert Widget.where("stock", 999).or_where("id", ws[0].id).count() == 0


def test_json_mutation_is_dirty():
    _, ws = make()
    w = Widget.find(ws[0].id)
    w.meta["added"] = True
    assert w.is_dirty("meta")
    w.save()
    assert Widget.find(w.id).meta == {"n": 0, "added": True}


def test_order_by_rejects_junk():
    from srv.db.query import Query
    with pytest.raises(ValueError):
        Query("t").order_by("name", "asc nulls first; drop table users --")


def test_chunk_with_or_where_terminates():
    from srv.db import table
    m, ws = make()
    seen = []
    for rows in table("widgets").where("id", ws[0].id).or_where("id", ws[1].id).chunk(1):
        seen.extend(r["id"] for r in rows)
        assert len(seen) < 10
    assert sorted(seen) == sorted([ws[0].id, ws[1].id])
