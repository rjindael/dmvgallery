"""
Schema builder for migrations. Postgres only, so it leans into Postgres:
identity keys, citext, jsonb, tsvector + generated columns, partial and
GIN/GiST/BRIN indexes, check constraints and enum types.

    def up(schema):
        with schema.create("plates") as t:
            t.id()
            t.text("text").index()
            t.jsonb("meta").default({})
            t.tsvector("search").generated("to_tsvector('simple', text)").gin()
            t.timestamps()
"""
import json

from srv.db import connection as db
from srv.db.connection import quote


class Expr:
    def __init__(self, sql):
        self.sql = sql


def expr(sql):
    return Expr(sql)


def _literal(value):
    if isinstance(value, Expr):
        return value.sql
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list)):
        return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"
    return "'" + str(value).replace("'", "''") + "'"


class Column:
    def __init__(self, table, name, type):
        self.table = table
        self.name = name
        self.type = type
        self._nullable = False
        self._default = None
        self._has_default = False
        self._primary = False
        self._unique = False
        self._generated = None
        self._identity = None
        self._check = None
        self._references = None
        self._collate = None
        self._change = False

    def nullable(self, value=True):
        self._nullable = value
        return self

    def default(self, value):
        self._default = value
        self._has_default = True
        return self

    def default_raw(self, sql):
        return self.default(Expr(sql))

    def primary(self):
        self._primary = True
        return self

    def unique(self):
        self._unique = True
        return self

    def identity(self, always=False):
        self._identity = "ALWAYS" if always else "BY DEFAULT"
        return self

    def generated(self, sql):
        """GENERATED ALWAYS AS (sql) STORED"""
        self._generated = sql
        return self

    def check(self, sql):
        self._check = sql
        return self

    def collate(self, collation):
        self._collate = collation
        return self

    def references(self, table, column="id"):
        self._references = {"table": table, "column": column, "on_delete": None, "on_update": None}
        return self

    def on_delete(self, action):
        self._references["on_delete"] = action.upper()
        return self

    def on_update(self, action):
        self._references["on_update"] = action.upper()
        return self

    def cascade(self):
        return self.on_delete("cascade")

    def null_on_delete(self):
        return self.on_delete("set null")

    def index(self, using=None, where=None, name=None):
        self.table.index([self.name], using=using, where=where, name=name)
        return self

    def gin(self, ops=None):
        self.table.index([self.name], using="gin", ops=ops)
        return self

    def trigram(self):
        """Trigram index for fast ILIKE '%foo%' lookups. Needs pg_trgm."""
        self.table.schema.extension("pg_trgm")
        self.table.index([self.name], using="gin", ops="gin_trgm_ops", name=f"{self.table.name}_{self.name}_trgm")
        return self

    def change(self):
        self._change = True
        return self

    def sql(self):
        parts = [quote(self.name), self.type]
        if self._collate:
            parts.append(f'COLLATE "{self._collate}"')
        if self._identity:
            parts.append(f"GENERATED {self._identity} AS IDENTITY")
        if self._generated:
            parts.append(f"GENERATED ALWAYS AS ({self._generated}) STORED")
        if not self._nullable and not self._primary:
            parts.append("NOT NULL")
        if self._has_default:
            parts.append(f"DEFAULT {_literal(self._default)}")
        if self._primary:
            parts.append("PRIMARY KEY")
        if self._unique:
            parts.append("UNIQUE")
        if self._check:
            parts.append(f"CHECK ({self._check})")
        if self._references:
            r = self._references
            parts.append(f"REFERENCES {quote(r['table'])} ({quote(r['column'])})")
            if r["on_delete"]:
                parts.append(f"ON DELETE {r['on_delete']}")
            if r["on_update"]:
                parts.append(f"ON UPDATE {r['on_update']}")
        return " ".join(parts)


class Blueprint:
    def __init__(self, schema, name, creating=True, unlogged=False, if_not_exists=False):
        self.schema = schema
        self.name = name
        self.creating = creating
        self.unlogged = unlogged
        self.if_not_exists = if_not_exists
        self.columns = []
        self.constraints = []
        self.after = []
        self.alters = []
        self._comment = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, *_):
        if exc_type is None:
            self.schema.run(self)

    def column(self, name, type):
        col = Column(self, name, type)
        self.columns.append(col)
        return col

    # types

    def id(self, name="id"):
        return self.column(name, "bigint").identity().primary()

    def uuid_id(self, name="id"):
        return self.column(name, "uuid").primary().default_raw("gen_random_uuid()")

    def big_integer(self, name):
        return self.column(name, "bigint")

    def integer(self, name):
        return self.column(name, "integer")

    def small_integer(self, name):
        return self.column(name, "smallint")

    def serial(self, name):
        return self.column(name, "integer").identity()

    def boolean(self, name):
        return self.column(name, "boolean")

    def string(self, name, length=255):
        return self.column(name, f"varchar({length})")

    def char(self, name, length):
        return self.column(name, f"char({length})")

    def text(self, name):
        return self.column(name, "text")

    def citext(self, name):
        self.schema.extension("citext")
        return self.column(name, "citext")

    def decimal(self, name, precision=10, scale=2):
        return self.column(name, f"numeric({precision}, {scale})")

    def float(self, name):
        return self.column(name, "double precision")

    def real(self, name):
        return self.column(name, "real")

    def date(self, name):
        return self.column(name, "date")

    def time(self, name):
        return self.column(name, "time")

    def timestamp(self, name, tz=True):
        return self.column(name, "timestamptz" if tz else "timestamp")

    def interval(self, name):
        return self.column(name, "interval")

    def uuid(self, name):
        return self.column(name, "uuid")

    def json(self, name):
        return self.column(name, "json")

    def jsonb(self, name):
        return self.column(name, "jsonb")

    def bytea(self, name):
        return self.column(name, "bytea")

    def inet(self, name):
        return self.column(name, "inet")

    def tsvector(self, name):
        return self.column(name, "tsvector")

    def array(self, name, of="text"):
        return self.column(name, f"{of}[]")

    def enum(self, name, type_name):
        """Column of a type made with schema.create_enum()."""
        return self.column(name, quote(type_name))

    def foreign_id(self, name, table=None, column="id"):
        if table is None:
            from srv.db.model import plural
            table = plural(name.removesuffix("_id"))
        return self.big_integer(name).references(table, column)

    def timestamps(self):
        self.timestamp("created_at").default_raw("now()")
        self.timestamp("updated_at").default_raw("now()")

    def soft_deletes(self):
        return self.timestamp("deleted_at").nullable().index(where='"deleted_at" IS NULL')

    # constraints / indexes

    def primary(self, columns):
        self.constraints.append(f"PRIMARY KEY ({', '.join(quote(c) for c in columns)})")
        return self

    def unique(self, columns, name=None):
        name = name or f"{self.name}_{'_'.join(columns)}_unique"
        self.constraints.append(f"CONSTRAINT {quote(name)} UNIQUE ({', '.join(quote(c) for c in columns)})")
        return self

    def check(self, sql, name=None):
        prefix = f"CONSTRAINT {quote(name)} " if name else ""
        self.constraints.append(f"{prefix}CHECK ({sql})")
        return self

    def index(self, columns, using=None, where=None, name=None, ops=None, unique=False, include=None, expression=None):
        if isinstance(columns, str):
            columns = [columns]
        label = "_".join(c if c.isidentifier() else "expr" for c in columns)
        name = name or f"{self.name}_{label}_{'unique' if unique else 'index'}"
        if expression:
            cols = expression
        else:
            cols = ", ".join(quote(c) + (f" {ops}" if ops else "") for c in columns)
        sql = f"CREATE {'UNIQUE ' if unique else ''}INDEX IF NOT EXISTS {quote(name)} ON {quote(self.name)}"
        if using:
            sql += f" USING {using}"
        sql += f" ({cols})"
        if include:
            sql += f" INCLUDE ({', '.join(quote(c) for c in include)})"
        if where:
            sql += f" WHERE {where}"
        self.after.append(sql)
        return self

    def unique_index(self, columns, **kw):
        return self.index(columns, unique=True, **kw)

    def brin(self, column):
        return self.index([column], using="brin")

    def comment(self, text):
        self._comment = text
        return self

    # alter only

    def drop_column(self, *names):
        for n in names:
            self.alters.append(f"DROP COLUMN IF EXISTS {quote(n)}")
        return self

    def rename_column(self, old, new):
        self.alters.append(f"RENAME COLUMN {quote(old)} TO {quote(new)}")
        return self

    def drop_index(self, name):
        self.after.append(f"DROP INDEX IF EXISTS {quote(name)}")
        return self

    def to_sql(self):
        statements = []
        if self.creating:
            body = ",\n    ".join([c.sql() for c in self.columns] + self.constraints)
            kind = "UNLOGGED TABLE" if self.unlogged else "TABLE"
            exists = "IF NOT EXISTS " if self.if_not_exists else ""
            statements.append(f"CREATE {kind} {exists}{quote(self.name)} (\n    {body}\n)")
        else:
            actions = list(self.alters)
            for c in self.columns:
                if c._change:
                    actions.append(f"ALTER COLUMN {quote(c.name)} TYPE {c.type}")
                    actions.append(f"ALTER COLUMN {quote(c.name)} {'DROP' if c._nullable else 'SET'} NOT NULL")
                    if c._has_default:
                        actions.append(f"ALTER COLUMN {quote(c.name)} SET DEFAULT {_literal(c._default)}")
                else:
                    actions.append(f"ADD COLUMN IF NOT EXISTS {c.sql()}")
            for con in self.constraints:
                actions.append(f"ADD {con}")
            if actions:
                statements.append(f"ALTER TABLE {quote(self.name)} " + ", ".join(actions))
        if self._comment:
            statements.append(f"COMMENT ON TABLE {quote(self.name)} IS {_literal(self._comment)}")
        statements.extend(self.after)
        return statements


class Schema:
    def __init__(self, dry=False):
        self.dry = dry
        self.log = []
        self._extensions = set()

    def statement(self, sql):
        self.log.append(sql)
        if not self.dry:
            db.execute(sql)

    def run(self, blueprint):
        for sql in blueprint.to_sql():
            self.statement(sql)

    def create(self, name, unlogged=False, if_not_exists=False):
        return Blueprint(self, name, creating=True, unlogged=unlogged, if_not_exists=if_not_exists)

    def table(self, name):
        return Blueprint(self, name, creating=False)

    def drop(self, name, cascade=False):
        self.statement(f"DROP TABLE IF EXISTS {quote(name)}{' CASCADE' if cascade else ''}")

    def rename(self, old, new):
        self.statement(f"ALTER TABLE {quote(old)} RENAME TO {quote(new)}")

    def has_table(self, name):
        return bool(db.scalar("SELECT to_regclass(%s) IS NOT NULL", [name]))

    def has_column(self, table, column):
        return bool(db.scalar(
            "SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = %s AND column_name = %s)",
            [table, column],
        ))

    def extension(self, name):
        if name in self._extensions:
            return
        self._extensions.add(name)
        self.statement(f"CREATE EXTENSION IF NOT EXISTS {quote(name)}")

    def create_enum(self, name, values):
        vals = ", ".join(_literal(v) for v in values)
        self.statement(
            f"DO $$ BEGIN CREATE TYPE {quote(name)} AS ENUM ({vals}); "
            f"EXCEPTION WHEN duplicate_object THEN NULL; END $$"
        )

    def drop_enum(self, name):
        self.statement(f"DROP TYPE IF EXISTS {quote(name)}")

    def create_view(self, name, sql, materialized=False):
        kind = "MATERIALIZED VIEW" if materialized else "OR REPLACE VIEW"
        self.statement(f"CREATE {kind} {quote(name)} AS {sql}")

    def drop_view(self, name, materialized=False):
        self.statement(f"DROP {'MATERIALIZED ' if materialized else ''}VIEW IF EXISTS {quote(name)}")

    def updated_at_trigger(self, table):
        """Keep updated_at fresh for writes that skip the ORM."""
        self.statement(
            "CREATE OR REPLACE FUNCTION circus_touch_updated_at() RETURNS trigger AS $$ "
            "BEGIN NEW.updated_at = now(); RETURN NEW; END $$ LANGUAGE plpgsql"
        )
        self.statement(
            f"CREATE OR REPLACE TRIGGER {quote(table + '_touch')} BEFORE UPDATE ON {quote(table)} "
            "FOR EACH ROW EXECUTE FUNCTION circus_touch_updated_at()"
        )

    def raw(self, sql):
        self.statement(sql)
