from function_app.channels.sms import parse_acs_sms_event


def test_parse_acs_event():
    evt = {"id": "evt1", "data": {"from": "+254712345678", "message": "hello", "to": "+15551234567"}}
    msg = parse_acs_sms_event(evt)
    assert msg is not None
    assert msg.channel == "sms"
    assert msg.identifier == "+254712345678"
    assert msg.text == "hello"
    assert msg.provider_message_id == "evt1"


def test_parse_acs_missing():
    assert parse_acs_sms_event({}) is None
