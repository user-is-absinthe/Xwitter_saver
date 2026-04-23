from app.utils.json_utils import dumps_int_list, loads_int_list


def test_cache_message_ids_serialization_roundtrip() -> None:
    payload = dumps_int_list([10, 20, 30])
    assert payload == "[10,20,30]"
    assert loads_int_list(payload) == [10, 20, 30]

