"""
Fluent query builder for Postgres.

    table("plates").where("state", "CA").where("score", ">", 3).latest().limit(20).get()
"""
import copy
import math
import re

from srv.db import connection as db
from srv.db.connection import quote

OPERATORS = {
    "=", "!=", "<>", "<", ">", "<=", ">=", "like", "not like", "ilike", "not ilike",
    "~", "~*", "!~", "!~*", "@>", "<@", "?", "&&", "is distinct from", "is not distinct from",
}


_UNSET = object()


class Raw:
    """Literal SQL fragment, optionally with bound params."""

    def __init__(self, sql, params=None):
        self.sql = sql
        self.params = list(params or [])

    def __repr__(self):
        return f"Raw({self.sql!r})"


def raw(sql, *params):
    return Raw(sql, params)


def _col(value):
    if isinstance(value, Raw):
        return value.sql
    if " as " in value.lower():
        name, alias = re.split(r"\s+as\s+", value, maxsplit=1, flags=re.I)
        return f"{_col(name.strip())} AS {quote(alias.strip())}"
    return quote(value)


JOIN_OPS = {"=", "!=", "<>", "<", ">", "<=", ">="}


class Paginator:
    def __init__(self, items, total, page, per_page):
        self.items = items
        self.total = total
        self.page = page
        self.per_page = per_page
        self.last_page = max(1, math.ceil(total / per_page)) if per_page else 1

    @classmethod
    def from_list(cls, items, page=1, per_page=15):
        """Paginate something that's already in memory."""
        items = list(items)
        page = max(1, int(page or 1))
        start = (page - 1) * per_page
        return cls(items[start:start + per_page], len(items), page, per_page)

    @property
    def has_more(self):
        return self.page < self.last_page

    @property
    def first_item(self):
        return (self.page - 1) * self.per_page + 1 if self.items else 0

    @property
    def last_item(self):
        return self.first_item + len(self.items) - 1 if self.items else 0

    def pages(self, window=2):
        """Page numbers to show: the ends plus a window around the current page, None where there's a gap."""
        keep = {1, self.last_page, *range(self.page - window, self.page + window + 1)}
        out = []
        for n in sorted(p for p in keep if 1 <= p <= self.last_page):
            if out and n - out[-1] > 2:
                out.append(None)
            elif out and n - out[-1] == 2:
                out.append(n - 1)  # a gap of one page isn't worth a "..."
            out.append(n)
        return out

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)

    def to_dict(self):
        return {
            "data": self.items,
            "total": self.total,
            "page": self.page,
            "per_page": self.per_page,
            "last_page": self.last_page,
            "from": self.first_item,
            "to": self.last_item,
            "pages": self.pages(),
        }


class Query:
    def __init__(self, table=None):
        self._table = table
        self._columns = []
        self._distinct = False
        self._distinct_on = []
        self._joins = []
        self._wheres = []
        # conditions the query is built on (a relation's key, a keyset): always ANDed outside the caller's
        self._fixed = []
        self._groups = []
        self._havings = []
        self._orders = []
        self._limit = None
        self._offset = None
        self._lock = None
        self._ctes = []

    def clone(self):
        return copy.copy(self)._copy_lists()

    def _copy_lists(self):
        for name in ("_columns", "_distinct_on", "_joins", "_wheres", "_fixed", "_groups", "_havings", "_orders", "_ctes"):
            setattr(self, name, list(getattr(self, name)))
        return self

    def table(self, name):
        self._table = name
        return self

    # select

    def select(self, *columns):
        self._columns = list(columns) or []
        return self

    def add_select(self, *columns):
        self._columns.extend(columns)
        return self

    def select_raw(self, sql, *params):
        self._columns.append(Raw(sql, params))
        return self

    def distinct(self, *on):
        self._distinct = True
        self._distinct_on = list(on)
        return self

    def with_cte(self, name, query, recursive=False):
        self._ctes.append((name, query, recursive))
        return self

    # joins

    def join(self, table, first, op=None, second=None, kind="INNER"):
        if second is None:
            op, second = "=", op
        self._joins.append((kind, table, first, op, second))
        return self

    def left_join(self, table, first, op=None, second=None):
        return self.join(table, first, op, second, kind="LEFT")

    def join_raw(self, sql, *params):
        self._joins.append(("RAW", Raw(sql, params), None, None, None))
        return self

    # where

    def _add_where(self, boolean, sql, params=()):
        self._wheres.append((boolean, sql, list(params)))
        return self

    def where(self, column, op=_UNSET, value=_UNSET, boolean="AND"):
        if callable(column) and not isinstance(column, (str, Raw)):
            nested = Query(self._table)
            column(nested)
            sql, params = nested._compile_wheres()
            if sql:
                self._add_where(boolean, f"({sql})", params)
            return self
        if isinstance(column, dict):
            for k, v in column.items():
                self.where(k, "=", v, boolean)
            return self
        if isinstance(column, Raw):
            return self._add_where(boolean, column.sql, column.params)

        # two arguments always means equality, so a user-supplied value can never
        # be mistaken for an operator (where("token", "!=") must not match everything)
        if value is _UNSET:
            if op is _UNSET or op is None:
                return self.where_null(column, boolean=boolean)
            op, value = "=", op
        if not isinstance(op, str):
            raise ValueError(f"unsupported operator {op!r}")
        op = op.lower()
        if op not in OPERATORS:
            raise ValueError(f"unsupported operator {op!r}")
        if value is None:
            if op in ("=", "is"):
                return self.where_null(column, boolean=boolean)
            if op in ("!=", "<>"):
                return self.where_not_null(column, boolean=boolean)
        if isinstance(value, Raw):
            return self._add_where(boolean, f"{_col(column)} {op.upper()} {value.sql}", value.params)
        return self._add_where(boolean, f"{_col(column)} {op.upper()} %s", [value])

    def or_where(self, column, op=_UNSET, value=_UNSET):
        return self.where(column, op, value, boolean="OR")

    def where_not(self, fn):
        nested = Query(self._table)
        fn(nested)
        sql, params = nested._compile_wheres()
        return self._add_where("AND", f"NOT ({sql})", params) if sql else self

    def where_raw(self, sql, *params):
        return self._add_where("AND", sql, params)

    def or_where_raw(self, sql, *params):
        return self._add_where("OR", sql, params)

    def where_column(self, first, op, second=None):
        if second is None:
            op, second = "=", op
        if op.lower() not in OPERATORS:
            raise ValueError(f"unsupported operator {op!r}")
        return self._add_where("AND", f"{_col(first)} {op} {_col(second)}")

    def where_in(self, column, values, boolean="AND", negate=False):
        if isinstance(values, Query):
            sql, params = values.to_sql()
            return self._add_where(boolean, f"{_col(column)} {'NOT IN' if negate else 'IN'} ({sql})", params)
        values = list(values)
        if not values:
            return self._add_where(boolean, "TRUE" if negate else "FALSE")
        op = "<> ALL" if negate else "= ANY"
        return self._add_where(boolean, f"{_col(column)} {op}(%s)", [values])

    def where_not_in(self, column, values):
        return self.where_in(column, values, negate=True)

    def or_where_in(self, column, values):
        return self.where_in(column, values, boolean="OR")

    def where_null(self, column, boolean="AND"):
        return self._add_where(boolean, f"{_col(column)} IS NULL")

    def where_not_null(self, column, boolean="AND"):
        return self._add_where(boolean, f"{_col(column)} IS NOT NULL")

    def where_between(self, column, low, high):
        return self._add_where("AND", f"{_col(column)} BETWEEN %s AND %s", [low, high])

    def where_exists(self, query, negate=False):
        sql, params = query.to_sql()
        return self._add_where("AND", f"{'NOT ' if negate else ''}EXISTS ({sql})", params)

    def where_not_exists(self, query):
        return self.where_exists(query, negate=True)

    def where_json(self, column, contains):
        """jsonb containment: where_json("meta", {"tags": ["cars"]})"""
        return self._add_where("AND", f"{_col(column)} @> %s", [contains])

    def where_search(self, column, text, language="simple", boolean="AND"):
        """Full text match against a tsvector column using websearch syntax."""
        return self._add_where(
            boolean,
            f"{_col(column)} @@ websearch_to_tsquery(%s::regconfig, %s)",
            [language, text],
        )

    def where_like(self, column, text, boolean="AND"):
        escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return self._add_where(boolean, f"{_col(column)} ILIKE %s", [f"%{escaped}%"])

    def when(self, condition, fn, otherwise=None):
        if condition:
            fn(self, condition) if fn.__code__.co_argcount > 1 else fn(self)
        elif otherwise:
            otherwise(self)
        return self

    # grouping / ordering

    def group_by(self, *columns):
        self._groups.extend(columns)
        return self

    def having(self, sql, *params):
        self._havings.append((sql, list(params)))
        return self

    def order_by(self, column, direction=None):
        if isinstance(column, Raw):
            self._orders.append(column)
            return self
        if direction is None:
            direction = "desc" if column.startswith("-") else "asc"
            column = column.lstrip("-")
        direction = direction.upper()
        nulls = ""
        if " NULLS " in direction:
            direction, _, n = direction.partition(" NULLS ")
            if n.strip() not in ("FIRST", "LAST"):
                raise ValueError(f"bad nulls ordering {n!r}")
            nulls = f" NULLS {n.strip()}"
        if direction not in ("ASC", "DESC"):
            raise ValueError(f"bad order direction {direction!r}")
        self._orders.append(f"{_col(column)} {direction}{nulls}")
        return self

    def order_by_raw(self, sql, *params):
        self._orders.append(Raw(sql, params))
        return self

    def latest(self, column="created_at"):
        return self.order_by(column, "desc")

    def oldest(self, column="created_at"):
        return self.order_by(column, "asc")

    def in_random_order(self):
        return self.order_by_raw("random()")

    def reorder(self):
        self._orders = []
        return self

    def limit(self, n):
        self._limit = None if n is None else int(n)
        return self

    def offset(self, n):
        self._offset = None if n is None else int(n)
        return self

    take = limit
    skip = offset

    def for_page(self, page, per_page=15):
        page = max(1, int(page))
        return self.offset((page - 1) * per_page).limit(per_page)

    def lock_for_update(self, skip_locked=False):
        self._lock = "FOR UPDATE SKIP LOCKED" if skip_locked else "FOR UPDATE"
        return self

    # compile

    def fixed_where(self, *args, **kwargs):
        """where(), but kept apart from the caller's conditions so an or_where can't get around it."""
        n = len(self._wheres)
        self.where(*args, **kwargs)
        self._fixed.extend(self._wheres[n:])
        del self._wheres[n:]
        return self

    def _compile_wheres(self):
        parts, params = [], []
        for i, (boolean, sql, p) in enumerate(self._wheres):
            parts.append(sql if i == 0 else f"{boolean} {sql}")
            params.extend(p)
        user = " ".join(parts)
        if not self._fixed:
            return user, params
        fixed, fparams = [], []
        for _, sql, p in self._fixed:
            fixed.append(sql)
            fparams.extend(p)
        if user:
            fixed.append(f"({user})")
        return " AND ".join(fixed), fparams + params

    def _compile_columns(self, params):
        if not self._columns:
            return f"{quote(self._table)}.*" if self._joins else "*"
        out = []
        for c in self._columns:
            if isinstance(c, Raw):
                out.append(c.sql)
                params.extend(c.params)
            elif isinstance(c, Query):
                sql, p = c.to_sql()
                out.append(f"({sql})")
                params.extend(p)
            else:
                out.append(_col(c))
        return ", ".join(out)

    def _compile_ctes(self, params):
        if not self._ctes:
            return ""
        recursive = any(r for _, _, r in self._ctes)
        parts = []
        for name, q, _ in self._ctes:
            sql, p = (q.sql, q.params) if isinstance(q, Raw) else q.to_sql()
            parts.append(f"{quote(name)} AS ({sql})")
            params.extend(p)
        return f"WITH {'RECURSIVE ' if recursive else ''}{', '.join(parts)} "

    def _compile_from(self, params):
        sql = f" FROM {_col(self._table)}" if self._table else ""
        for kind, table, first, op, second in self._joins:
            if kind == "RAW":
                sql += f" {table.sql}"
                params.extend(table.params)
            else:
                if op not in JOIN_OPS:
                    raise ValueError(f"bad join operator {op!r}")
                sql += f" {kind} JOIN {_col(table)} ON {_col(first)} {op} {_col(second)}"
        return sql

    def to_sql(self):
        params = []
        sql = self._compile_ctes(params) + "SELECT "
        if self._distinct_on:
            sql += f"DISTINCT ON ({', '.join(_col(c) for c in self._distinct_on)}) "
        elif self._distinct:
            sql += "DISTINCT "
        sql += self._compile_columns(params)
        sql += self._compile_from(params)
        where, wp = self._compile_wheres()
        if where:
            sql += f" WHERE {where}"
            params.extend(wp)
        if self._groups:
            sql += " GROUP BY " + ", ".join(_col(g) for g in self._groups)
        if self._havings:
            sql += " HAVING " + " AND ".join(h for h, _ in self._havings)
            for _, p in self._havings:
                params.extend(p)
        if self._orders:
            rendered = []
            for o in self._orders:
                if isinstance(o, Raw):
                    rendered.append(o.sql)
                    params.extend(o.params)
                else:
                    rendered.append(o)
            sql += " ORDER BY " + ", ".join(rendered)
        if self._limit is not None:
            sql += f" LIMIT {self._limit}"
        if self._offset:
            sql += f" OFFSET {self._offset}"
        if self._lock:
            sql += f" {self._lock}"
        return sql, params

    def __str__(self):
        return self.to_sql()[0]

    # reading

    def _fetch(self):
        sql, params = self.to_sql()
        return db.select(sql, params)

    def get(self):
        return self._fetch()

    def first(self):
        rows = self.clone().limit(1).get()
        return rows[0] if rows else None

    def find(self, id, key="id"):
        return self.clone().where(key, id).first()

    def value(self, column):
        row = self.clone().select(column).limit(1)._fetch()
        return next(iter(row[0].values())) if row else None

    def pluck(self, column, key=None):
        cols = [column] if key is None else [column, key]
        rows = self.clone().select(*cols)._fetch()
        name = column.split(".")[-1]
        if key is None:
            return [r[name] for r in rows]
        return {r[key.split(".")[-1]]: r[name] for r in rows}

    def exists(self):
        sql, params = self.clone().reorder().limit(None).offset(None).to_sql()
        return db.scalar(f"SELECT EXISTS ({sql})", params)

    def _aggregate(self, fn, column="*"):
        q = self.clone().reorder().limit(None).offset(None)
        if q._groups or q._distinct:
            sql, params = q.to_sql()
            return db.scalar(f"SELECT {fn}({column if column == '*' else quote(column.split('.')[-1])}) FROM ({sql}) AS agg", params)
        q._columns = [Raw(f"{fn}({column if column == '*' else _col(column)}) AS aggregate")]
        sql, params = q.to_sql()
        return db.scalar(sql, params)

    def count(self, column="*"):
        return self._aggregate("count", column) or 0

    def sum(self, column):
        return self._aggregate("sum", column) or 0

    def avg(self, column):
        return self._aggregate("avg", column)

    def min(self, column):
        return self._aggregate("min", column)

    def max(self, column):
        return self._aggregate("max", column)

    def estimate(self):
        """Planner row estimate. Way cheaper than count(*) on big tables."""
        sql, params = self.clone().reorder().limit(None).offset(None).to_sql()
        rows = db.select(f"EXPLAIN (FORMAT JSON) {sql}", params)
        plan = next(iter(rows[0].values()))
        return int(plan[0]["Plan"]["Plan Rows"])

    def paginate(self, page=1, per_page=15, total=None):
        page = max(1, int(page or 1))
        per_page = max(1, min(int(per_page or 15), 500))
        if total is None:
            total = self.count()
        # past the end is the last page, not a huge OFFSET scan
        page = min(page, max(1, math.ceil(total / per_page)))
        items = self.clone().for_page(page, per_page).get()
        return Paginator(items, total, page, per_page)

    def chunk(self, size, key="id"):
        """Yield batches using keyset pagination on `key` (no OFFSET scans)."""
        last = None
        while True:
            q = self.clone().reorder().order_by(key, "asc").limit(size)
            # the caller's conditions in one group, so an or_where in them can't skip the keyset
            sql, params = q._compile_wheres()
            q._fixed, q._wheres = ([("AND", f"({sql})", params)] if sql else []), []
            if last is not None:
                q.where(key, ">", last)
            rows = q.get()
            if not rows:
                return
            yield rows
            last = _get(rows[-1], key.split(".")[-1])
            if len(rows) < size:
                return

    def lazy(self, size=1000, key="id"):
        for rows in self.chunk(size, key):
            yield from rows

    # writing

    def _returning(self, returning):
        if not returning:
            return ""
        if returning is True or returning == "*":
            return " RETURNING *"
        if isinstance(returning, str):
            returning = [returning]
        return " RETURNING " + ", ".join(quote(c) for c in returning)

    def _insert_sql(self, rows):
        columns = list(rows[0].keys())
        if any(set(r) != set(columns) for r in rows[1:]):
            raise ValueError("every row in one insert needs the same keys")
        placeholders = "(" + ", ".join(["%s"] * len(columns)) + ")"
        params = []
        for row in rows:
            params.extend(row.get(c) for c in columns)
        sql = (
            f"INSERT INTO {quote(self._table)} ({', '.join(quote(c) for c in columns)}) "
            f"VALUES {', '.join([placeholders] * len(rows))}"
        )
        return sql, params, columns

    def insert(self, values, returning=None):
        rows = [values] if isinstance(values, dict) else list(values)
        if not rows:
            return [] if returning else 0
        sql, params, _ = self._insert_sql(rows)
        sql += self._returning(returning)
        if returning:
            return db.select(sql, params)
        return db.execute(sql, params)

    def insert_get_id(self, values, key="id"):
        return self.insert(values, returning=[key])[0][key]

    def insert_or_ignore(self, values, conflict=None):
        rows = [values] if isinstance(values, dict) else list(values)
        if not rows:
            return 0
        sql, params, _ = self._insert_sql(rows)
        target = f" ({', '.join(quote(c) for c in conflict)})" if conflict else ""
        return db.execute(sql + f" ON CONFLICT{target} DO NOTHING", params)

    def upsert(self, values, conflict, update=None, returning=None):
        """INSERT ... ON CONFLICT (conflict) DO UPDATE SET update = EXCLUDED.update"""
        rows = [values] if isinstance(values, dict) else list(values)
        if not rows:
            return [] if returning else 0
        if isinstance(conflict, str):
            conflict = [conflict]
        sql, params, columns = self._insert_sql(rows)
        if update is None:
            update = [c for c in columns if c not in conflict]
        sql += f" ON CONFLICT ({', '.join(quote(c) for c in conflict)})"
        if isinstance(update, dict):
            sets = []
            for k, v in update.items():
                if isinstance(v, Raw):
                    sets.append(f"{quote(k)} = {v.sql}")
                    params.extend(v.params)
                else:
                    sets.append(f"{quote(k)} = %s")
                    params.append(v)
            sql += " DO UPDATE SET " + ", ".join(sets)
        elif update:
            sql += " DO UPDATE SET " + ", ".join(f"{quote(c)} = EXCLUDED.{quote(c)}" for c in update)
        else:
            sql += " DO NOTHING"
        sql += self._returning(returning)
        if returning:
            return db.select(sql, params)
        return db.execute(sql, params)

    def _where_clause(self):
        where, params = self._compile_wheres()
        return (f" WHERE {where}" if where else ""), params

    def _no_limit(self, what):
        # postgres UPDATE/DELETE have no LIMIT/ORDER/JOIN; quietly ignoring them would hit every matching row
        if self._limit is not None or self._orders or self._joins:
            raise ValueError(f"{what}() can't use limit, order_by or joins; select the ids first and where_in them")

    def update(self, values, returning=None):
        self._no_limit("update")
        if not values:
            return 0
        sets, params = [], []
        for k, v in values.items():
            if isinstance(v, Raw):
                sets.append(f"{quote(k)} = {v.sql}")
                params.extend(v.params)
            else:
                sets.append(f"{quote(k)} = %s")
                params.append(v)
        where, wp = self._where_clause()
        sql = f"UPDATE {quote(self._table)} SET {', '.join(sets)}{where}" + self._returning(returning)
        params.extend(wp)
        if returning:
            return db.select(sql, params)
        return db.execute(sql, params)

    def increment(self, column, amount=1, extra=None):
        values = {column: Raw(f"{quote(column)} + %s", [amount])}
        values.update(extra or {})
        return self.update(values)

    def decrement(self, column, amount=1, extra=None):
        return self.increment(column, -amount, extra)

    def delete(self, returning=None):
        self._no_limit("delete")
        where, params = self._where_clause()
        sql = f"DELETE FROM {quote(self._table)}{where}" + self._returning(returning)
        if returning:
            return db.select(sql, params)
        return db.execute(sql, params)

    def truncate(self, cascade=False):
        db.execute(f"TRUNCATE {quote(self._table)} RESTART IDENTITY{' CASCADE' if cascade else ''}")


def _get(row, key):
    return row[key] if isinstance(row, dict) else getattr(row, key)


def table(name):
    return Query(name)
