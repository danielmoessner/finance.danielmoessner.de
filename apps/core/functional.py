from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, Protocol


def to_list(obj):
    if isinstance(obj, list):
        return obj
    return list(obj)


def group_by[I, G](items: list[I], fn: Callable[[I], G]) -> dict[G, list[I]]:
    grouped: dict[G, list[I]] = {}
    for item in items:
        key = fn(item)
        if key not in grouped:
            grouped[key] = []
        grouped[key].append(item)
    return grouped


def set_default[K, C](
    obj: dict[K, C],
    keys: Iterable[K],
    default: Callable[[], C],
) -> dict[K, C]:
    ret = obj.copy()
    for key in keys:
        if key not in ret:
            ret[key] = default()
    return ret


def for_each[I](items: Iterable[I], fn: Callable[[I], Any | None]):
    for item in items:
        fn(item)


def get_values[V](obj: Mapping[Any, V]) -> list[V]:
    return list(obj.values())


def flatten[I](items: Iterable[Iterable[I]]) -> list[I]:
    return [item for sublist in items for item in sublist]


def dict_map[K, V, R](obj: Mapping[K, V], fn: Callable[[V], R]) -> dict[K, R]:
    return {k: fn(v) for k, v in obj.items()}


def list_map[I, O](items: Iterable[I], fn: Callable[[I], O]) -> list[O]:
    return list(map(fn, items))


def list_create[I](count: int, start: I, fn: Callable[[I], I]) -> list[I]:
    return [start, *[fn(start) for _ in range(count - 1)]]


def list_filter[I](items: Iterable[I], fn: Callable[[I], bool]) -> list[I]:
    return list(filter(fn, items))


def take_single[I](items: list[I], pos: int) -> I | None:
    if len(items) > pos:
        return items[pos]
    return None


def list_reduce[I, R](items: Iterable[I], fn: Callable[[R, I], R], initial: R) -> R:
    ret = initial
    for item in items:
        ret = fn(ret, item)
    return ret


def list_unique[I](items: Sequence[I]) -> list[I]:
    return list(set(items))


def list_sort[I](
    items: list[I],
    key: Callable[[I], Any | list[Any]],
    reverse=False,
) -> list[I]:
    return sorted(items, key=key, reverse=reverse)


def list_find[I](items: Sequence[I], key: Callable[[I], bool]) -> I | None:
    for item in items:
        if key(item):
            return item
    return None


class SupportsAdd(Protocol):
    def __add__(self, other: Any) -> Any: ...

    def __radd__(self, other: Any) -> Any: ...


class list_sum_Dummy:
    def __add__(self, other: Any) -> Any:
        return other

    def __radd__(self, other: Any) -> Any:
        return other


def list_sum[I: SupportsAdd](items: Iterable[I]) -> I:
    res = sum(items, list_sum_Dummy())
    assert not isinstance(res, list_sum_Dummy)
    return res
