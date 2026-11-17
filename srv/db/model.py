"""
Active record models, loosely after Eloquent.

    class Plate(Model):
        fillable = ["text", "state_code", "status"]
        casts = {"meta": "json"}

        state = BelongsTo("State", foreign_key="state_code", owner_key="code")
        votes = HasMany("Vote")

        def scope_approved(self, q):
            return q.where("status", "approved")

    Plate.approved().with_("state").latest().paginate(page)
"""
import copy
import inspect
import json
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from psycopg.types.json import Jsonb

from srv.db import connection as db
from srv.db.connection import quote
from srv.db.query import Paginator, Query, Raw

_registry = {}


class ModelNotFound(LookupError):
    def __init__(self, model, id=None):
        self.model = model
        self.id = id
        super().__init__(f"{model.__name__} {id!r} not found" if id is not None else f"no {model.__name__} found")


def snake(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def plural(word):
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "z", "ch", "sh")):
        return word + "es"
    return word + "s"


def resolve(model):
    if isinstance(model, str):
        try:
            return _registry[model]
        except KeyError:
            raise LookupError(f"model {model!r} is not defined (or not imported yet)")
    return model


def now():
    return datetime.now(timezone.utc)


# casts

class Cast:
    def get(self, value):
        return value

    def set(self, value):
        return value


class JsonCast(Cast):
    def get(self, value):
        if isinstance(value, str):
            return json.loads(value)
        return value

    def set(self, value):
        return None if value is None else Jsonb(value)


class BoolCast(Cast):
    def get(self, value):
        return None if value is None else bool(value)

    set = get


class IntCast(Cast):
    def get(self, value):
        return None if value is None else int(value)

    set = get


class FloatCast(Cast):
    def get(self, value):
        return None if value is None else float(value)

    set = get


class DateTimeCast(Cast):
    def get(self, value):
        if isinstance(value, str):
            return datetime.fromisoformat(value)
        return value

    set = get


class DateCast(Cast):
    def get(self, value):
        if isinstance(value, str):
            return date.fromisoformat(value)
        if isinstance(value, datetime):
            return value.date()
        return value

    set = get


class EnumCast(Cast):
    def __init__(self, enum):
        self.enum = enum

    def get(self, value):
        return None if value is None else self.enum(value)

    def set(self, value):
        return None if value is None else self.enum(value).value


CASTS = {
    "json": JsonCast(),
    "jsonb": JsonCast(),
    "bool": BoolCast(),
    "int": IntCast(),
    "float": FloatCast(),
    "datetime": DateTimeCast(),
    "date": DateCast(),
}


def _cast(spec):
    if isinstance(spec, Cast):
        return spec
    if isinstance(spec, str):
        return CASTS[spec]
    if isinstance(spec, type):
        import enum
        if issubclass(spec, enum.Enum):
            return EnumCast(spec)
        if issubclass(spec, Cast):
            return spec()
    raise TypeError(f"unknown cast {spec!r}")


# relations

class Relation:
    many = False

    def __init__(self, model):
        self._model = model
        self.name = None
        self.owner = None

    def __set_name__(self, owner, name):
        self.owner = owner
        self.name = name

    @property
    def model(self):
        return resolve(self._model)

    def __get__(self, instance, owner):
        if instance is None:
            return self
        if self.name not in instance._relations:
            instance._relations[self.name] = self.fetch(instance)
        return instance._relations[self.name]

    def __set__(self, instance, value):
        instance._relations[self.name] = value

    def fetch(self, instance):
        q = self.query(instance)
        if q is None:
            return [] if self.many else None
        return q.get() if self.many else q.first()

    def query(self, instance):
        raise NotImplementedError

    def eager(self, models, constrain=None):
        raise NotImplementedError

    def _match(self, models, results, local, foreign):
        if self.many:
            buckets = {}
            for r in results:
                buckets.setdefault(r._attributes.get(foreign), []).append(r)
            for m in models:
                m._relations[self.name] = buckets.get(m._attributes.get(local), [])
        else:
            index = {r._attributes.get(foreign): r for r in results}
            for m in models:
                m._relations[self.name] = index.get(m._attributes.get(local))


class BelongsTo(Relation):
    def __init__(self, model, foreign_key=None, owner_key=None):
        super().__init__(model)
        self._foreign_key = foreign_key
        self._owner_key = owner_key

    @property
    def foreign_key(self):
        return self._foreign_key or f"{self.name}_id"

    @property
    def owner_key(self):
        return self._owner_key or self.model.primary_key

    def query(self, instance):
        value = instance._attributes.get(self.foreign_key)
        if value is None:
            return None
        return self.model.query().fixed_where(self.owner_key, value)

    def eager(self, models, constrain=None):
        keys = {m._attributes.get(self.foreign_key) for m in models} - {None}
        q = self.model.query().where_in(self.owner_key, list(keys))
        if constrain:
            constrain(q)
        results = q.get() if keys else []
        self._match(models, results, self.foreign_key, self.owner_key)
        return results

    def associate(self, instance, related):
        instance._attributes[self.foreign_key] = related._attributes[self.owner_key]
        instance._relations[self.name] = related


class HasMany(Relation):
    many = True

    def __init__(self, model, foreign_key=None, local_key=None):
        super().__init__(model)
        self._foreign_key = foreign_key
        self._local_key = local_key

    @property
    def foreign_key(self):
        return self._foreign_key or f"{snake(self.owner.__name__)}_id"

    @property
    def local_key(self):
        return self._local_key or self.owner.primary_key

    def query(self, instance):
        value = instance._attributes.get(self.local_key)
        if value is None:
            return None
        return self.model.query().fixed_where(self.foreign_key, value)

    def eager(self, models, constrain=None):
        keys = {m._attributes.get(self.local_key) for m in models} - {None}
        q = self.model.query().where_in(self.foreign_key, list(keys))
        if constrain:
            constrain(q)
        results = q.get() if keys else []
        self._match(models, results, self.local_key, self.foreign_key)
        return results

    def count_subquery(self):
        owner = self.owner
        trashed = ' AND sub."deleted_at" IS NULL' if self.model.soft_deletes else ""
        return Raw(
            f'(SELECT count(*) FROM "{self.model.table}" AS sub '
            f'WHERE sub."{self.foreign_key}" = "{owner.table}"."{self.local_key}"{trashed})'
        )

    def create(self, instance, **attrs):
        attrs[self.foreign_key] = instance._attributes[self.local_key]
        return self.model.create(**attrs)


class HasOne(HasMany):
    many = False


class BelongsToMany(Relation):
    many = True

    def __init__(self, model, pivot=None, foreign_pivot_key=None, related_pivot_key=None):
        super().__init__(model)
        self._pivot = pivot
        self._fpk = foreign_pivot_key
        self._rpk = related_pivot_key

    @property
    def pivot(self):
        if self._pivot:
            return self._pivot
        return "_".join(sorted([snake(self.owner.__name__), snake(self.model.__name__)]))

    @property
    def foreign_pivot_key(self):
        return self._fpk or f"{snake(self.owner.__name__)}_id"

    @property
    def related_pivot_key(self):
        return self._rpk or f"{snake(self.model.__name__)}_id"

    def _base(self):
        m = self.model
        return (
            m.query()
            .select(f"{m.table}.*", Raw(f'"{self.pivot}"."{self.foreign_pivot_key}" AS "_pivot_owner"'))
            .join(self.pivot, f"{self.pivot}.{self.related_pivot_key}", f"{m.table}.{m.primary_key}")
        )

    def query(self, instance):
        value = instance._attributes.get(self.owner.primary_key)
        if value is None:
            return None
        return self._base().fixed_where(f"{self.pivot}.{self.foreign_pivot_key}", value)

    def eager(self, models, constrain=None):
        pk = self.owner.primary_key
        keys = {m._attributes.get(pk) for m in models} - {None}
        q = self._base().where_in(f"{self.pivot}.{self.foreign_pivot_key}", list(keys))
        if constrain:
            constrain(q)
        results = q.get() if keys else []
        self._match(models, results, pk, "_pivot_owner")
        return results

    def attach(self, instance, ids, extra=None):
        ids = ids if isinstance(ids, (list, tuple, set)) else [ids]
        rows = [{self.foreign_pivot_key: instance.key, self.related_pivot_key: i, **(extra or {})} for i in ids]
        Query(self.pivot).insert_or_ignore(rows)
        instance._relations.pop(self.name, None)

    def detach(self, instance, ids=None):
        q = Query(self.pivot).where(self.foreign_pivot_key, instance.key)
        if ids is not None:
            q.where_in(self.related_pivot_key, ids if isinstance(ids, (list, tuple, set)) else [ids])
        q.delete()
        instance._relations.pop(self.name, None)

    def sync(self, instance, ids):
        with db.transaction():
            self.detach(instance)
            if ids:
                self.attach(instance, ids)


# query

class ModelQuery(Query):
    def __init__(self, model):
        super().__init__(model.table)
        self.model = model
        self._eager = {}
        self._with_trashed = False

    def _copy_lists(self):
        super()._copy_lists()
        self._eager = dict(self._eager)
        return self

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        scope = inspect.getattr_static(self.model, f"scope_{name}", None)
        if isinstance(scope, (classmethod, staticmethod)):
            scope = scope.__func__
        if scope is None:
            raise AttributeError(f"{self.model.__name__} query has no method or scope {name!r}")

        def call(*args, **kwargs):
            result = scope(self.model, self, *args, **kwargs)
            return self if result is None else result
        return call

    def with_(self, *relations, **constrained):
        """with_("state", "votes.user", votes=lambda q: q.latest())"""
        for r in relations:
            self._eager.setdefault(r, None)
        self._eager.update(constrained)
        return self

    def with_count(self, *relations):
        for name in relations:
            rel = getattr(self.model, name)
            if not self._columns:
                self._columns = [f"{self.model.table}.*"]
            sub = rel.count_subquery()
            self._columns.append(Raw(f'{sub.sql} AS "{name}_count"'))
        return self

    def with_trashed(self):
        self._with_trashed = True
        return self

    def only_trashed(self):
        self._with_trashed = True
        return self.where_not_null(f"{self.model.table}.deleted_at")

    def _scoped(self):
        if self.model.soft_deletes and not self._with_trashed:
            q = Query.clone(self)
            q._with_trashed = True
            scope = ("AND", f'"{self.model.table}"."deleted_at" IS NULL', [])
            # group the caller's conditions so an or_where can't escape the scope
            sql, params = Query._compile_wheres(q)
            q._wheres = [scope, ("AND", f"({sql})", params)] if sql else [scope]
            q._fixed = []
            return q
        return None

    def to_sql(self):
        q = self._scoped()
        return Query.to_sql(q) if q else super().to_sql()

    def _where_clause(self):
        q = self._scoped()
        return Query._where_clause(q) if q else super()._where_clause()

    def get(self):
        models = [self.model.hydrate(r) for r in self._fetch()]
        if models and self._eager:
            load(models, self._eager)
        return models

    def find(self, id, key=None):
        if isinstance(id, (list, tuple, set)):
            return self.clone().where_in(key or self.model.primary_key, list(id)).get()
        return self.clone().where(f"{self.model.table}.{key or self.model.primary_key}", id).first()

    def find_or_fail(self, id):
        found = self.find(id)
        if found is None:
            raise ModelNotFound(self.model, id)
        return found

    def first_or_fail(self):
        found = self.first()
        if found is None:
            raise ModelNotFound(self.model)
        return found

    def first_or_create(self, attrs, values=None):
        found = self.clone().where(attrs).first()
        return found or self.model.create(**attrs, **(values or {}))

    def update_or_create(self, attrs, values):
        found = self.clone().where(attrs).first()
        if found:
            found.update(**values)
            return found
        return self.model.create(**attrs, **values)

    def paginate(self, page=1, per_page=None, total=None):
        return super().paginate(page, per_page or self.model.per_page, total)

    def create(self, **attrs):
        return self.model.create(**attrs)

    def delete(self, returning=None):
        if self.model.soft_deletes and not self._with_trashed:
            return self.update({"deleted_at": now()})
        return super().delete(returning)

    def force_delete(self):
        self._with_trashed = True
        return Query.delete(self)


def load(models, relations):
    """Eager load relations (dotted for nested) onto already-fetched models."""
    if isinstance(relations, (list, tuple)):
        relations = {r: None for r in relations}
    tree = {}
    for path, constrain in relations.items():
        head, _, rest = path.partition(".")
        node = tree.setdefault(head, {"constrain": None, "children": {}})
        if rest:
            node["children"][rest] = constrain
        else:
            node["constrain"] = constrain
    for name, node in tree.items():
        rel = getattr(type(models[0]), name, None)
        if not isinstance(rel, Relation):
            raise AttributeError(f"{type(models[0]).__name__} has no relation {name!r}")
        results = rel.eager(models, node["constrain"])
        if node["children"] and results:
            load(results, node["children"])


def _snapshot(row):
    """Copy of the row where dicts/lists are copied too, so mutating meta["x"] counts as a change."""
    return {k: copy.deepcopy(v) if isinstance(v, (dict, list)) else v for k, v in row.items()}


class ModelMeta(type):
    def __new__(mcs, name, bases, ns):
        cls = super().__new__(mcs, name, bases, ns)
        if ns.get("__abstract__"):
            return cls
        if not ns.get("table"):
            cls.table = plural(snake(name))
        cls._casts = {k: _cast(v) for k, v in getattr(cls, "casts", {}).items()}
        _registry[name] = cls
        return cls

    def __getattr__(cls, name):
        # Plate.where(...) etc. proxy onto a fresh query
        if name.startswith("_") or name in ("table",):
            raise AttributeError(name)
        return getattr(cls.query(), name)


class Model(metaclass=ModelMeta):
    __abstract__ = True

    table = None
    primary_key = "id"
    timestamps = True
    soft_deletes = False
    fillable = None
    # nothing is mass assignable until you say so with fillable (or loosen guarded)
    guarded = ("*",)
    hidden = ()
    appends = ()
    casts = {}
    per_page = 15

    def __init__(self, **attrs):
        object.__setattr__(self, "_attributes", {})
        object.__setattr__(self, "_original", {})
        object.__setattr__(self, "_relations", {})
        object.__setattr__(self, "_exists", False)
        self.fill(**attrs)

    @classmethod
    def query(cls):
        return ModelQuery(cls)

    @classmethod
    def hydrate(cls, row):
        m = cls.__new__(cls)
        object.__setattr__(m, "_attributes", dict(row))
        object.__setattr__(m, "_original", _snapshot(row))
        object.__setattr__(m, "_relations", {})
        object.__setattr__(m, "_exists", True)
        return m

    @classmethod
    def all(cls):
        return cls.query().get()

    @classmethod
    def create(cls, **attrs):
        m = cls(**attrs)
        m.save()
        return m

    @classmethod
    def insert_many(cls, rows, chunk=1000):
        """Bulk insert raw dicts. Skips events and mass-assignment checks."""
        stamp = now()
        total = 0
        batch = []
        for row in rows:
            row = {k: cls._casts[k].set(v) if k in cls._casts else v for k, v in row.items()}
            if cls.timestamps:
                row.setdefault("created_at", stamp)
                row.setdefault("updated_at", stamp)
            batch.append(row)
            if len(batch) >= chunk:
                total += Query(cls.table).insert(batch)
                batch = []
        if batch:
            total += Query(cls.table).insert(batch)
        return total

    @property
    def exists(self):
        return self._exists

    @property
    def key(self):
        return self._attributes.get(self.primary_key)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        attrs = self.__dict__.get("_attributes", {})
        if name in attrs:
            value = attrs[name]
            cast = self._casts.get(name)
            return cast.get(value) if cast else value
        raise AttributeError(f"{type(self).__name__} has no attribute {name!r}")

    def __setattr__(self, name, value):
        if name.startswith("_") or isinstance(inspect.getattr_static(type(self), name, None), (property, Relation)):
            object.__setattr__(self, name, value)
        else:
            self._attributes[name] = value

    def __getitem__(self, name):
        return getattr(self, name)

    def __contains__(self, name):
        return name in self._attributes

    def __eq__(self, other):
        return type(self) is type(other) and self.key is not None and self.key == other.key

    def __hash__(self):
        return hash((type(self).__name__, self.key))

    def __repr__(self):
        return f"<{type(self).__name__} {self.key!r}>"

    def get(self, name, default=None):
        try:
            return getattr(self, name)
        except AttributeError:
            return default

    def _fillable(self, key):
        if key.startswith("_"):
            return False
        if self.fillable is not None:
            return key in self.fillable
        return "*" not in self.guarded and key not in self.guarded

    def fill(self, **attrs):
        for k, v in attrs.items():
            if self._fillable(k):
                setattr(self, k, v)
        return self

    def force_fill(self, **attrs):
        for k, v in attrs.items():
            if k.startswith("_"):
                raise ValueError(f"{k!r} is not a column")
            setattr(self, k, v)
        return self

    def is_dirty(self, *names):
        dirty = self.dirty()
        return bool(dirty) if not names else any(n in dirty for n in names)

    def dirty(self):
        return {k: v for k, v in self._attributes.items() if k not in self._original or self._original[k] != v}

    def _fire(self, event):
        hook = getattr(self, event, None)
        if callable(hook):
            return hook()

    def _db_values(self, values):
        return {k: self._casts[k].set(v) if k in self._casts else v for k, v in values.items()}

    def save(self):
        if self._fire("saving") is False:
            return False
        if self._exists:
            dirty = self.dirty()
            if not dirty:
                return True
            if self._fire("updating") is False:
                return False
            if self.timestamps and "updated_at" not in dirty:
                self._attributes["updated_at"] = dirty["updated_at"] = now()
            rows = (
                Query(self.table)
                .where(self.primary_key, self.key)
                .update(self._db_values(dirty), returning=True)
            )
            if rows:
                self._attributes.update(rows[0])
            self._fire("updated")
        else:
            if self._fire("creating") is False:
                return False
            if self.timestamps:
                stamp = now()
                self._attributes.setdefault("created_at", stamp)
                self._attributes.setdefault("updated_at", stamp)
            values = self._db_values(self._attributes)
            if values:
                row = Query(self.table).insert(values, returning=True)[0]
            else:
                row = db.select_one(f'INSERT INTO "{self.table}" DEFAULT VALUES RETURNING *')
            self._attributes.update(row)
            object.__setattr__(self, "_exists", True)
            self._fire("created")
        object.__setattr__(self, "_original", _snapshot(self._attributes))
        self._fire("saved")
        return True

    def update(self, **attrs):
        self.fill(**attrs)
        return self.save()

    def delete(self):
        if not self._exists:
            return False
        if self._fire("deleting") is False:
            return False
        q = Query(self.table).where(self.primary_key, self.key)
        if self.soft_deletes:
            self._attributes["deleted_at"] = now()
            q.update({"deleted_at": self._attributes["deleted_at"]})
        else:
            q.delete()
            object.__setattr__(self, "_exists", False)
        self._fire("deleted")
        return True

    def restore(self):
        self._attributes["deleted_at"] = None
        return self.save()

    def increment(self, column, amount=1):
        rows = Query(self.table).where(self.primary_key, self.key).update(
            {column: Raw(f"{quote(column)} + %s", [amount])}, returning=[column]
        )
        if rows:
            self._attributes[column] = self._original[column] = rows[0][column]
        return self

    def refresh(self):
        row = Query(self.table).where(self.primary_key, self.key).first()
        if row is None:
            raise ModelNotFound(type(self), self.key)
        object.__setattr__(self, "_attributes", dict(row))
        object.__setattr__(self, "_original", _snapshot(row))
        self._relations.clear()
        return self

    def related(self, name):
        """Query builder for a relation, for further filtering: user.related("posts").latest()"""
        rel = getattr(type(self), name)
        return rel.query(self)

    def load(self, *relations):
        load([self], list(relations))
        return self

    def to_dict(self):
        out = {}
        for k in self._attributes:
            if k in self.hidden or k.startswith("_pivot"):
                continue
            out[k] = getattr(self, k)
        for name, value in self._relations.items():
            if name in self.hidden:
                continue
            if isinstance(value, list):
                out[name] = [v.to_dict() for v in value]
            else:
                out[name] = value.to_dict() if value is not None else None
        for name in self.appends:
            out[name] = getattr(self, name)
        return out


def serialize(value):
    """json.dumps default= hook that understands models and friends."""
    if isinstance(value, Model):
        return value.to_dict()
    if isinstance(value, Paginator):
        return value.to_dict()
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (set, frozenset, tuple)):
        return list(value)
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if hasattr(value, "value") and hasattr(type(value), "__members__"):
        return value.value
    raise TypeError(f"{type(value).__name__} is not JSON serializable")
