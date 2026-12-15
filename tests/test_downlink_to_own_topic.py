"""A downlink that another client publishes under this gateway's own id must reach the
radio; the gateway's own uplinks coming back on that topic must not."""
import os
import sys
from unittest.mock import MagicMock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handlers.mqtt import MQTTHandler
from meshtastic.protobuf import mqtt_pb2, portnums_pb2


def _deliver(gateway_id, packet_setup, topic="msh/EU_868/2/e/LongFast/!mynode"):
    handler = MQTTHandler(MagicMock(), "mynode")
    callback = MagicMock()
    handler.on_message_callback = callback
    envelope = mqtt_pb2.ServiceEnvelope()
    if gateway_id is not None:
        envelope.gateway_id = gateway_id
    packet_setup(envelope.packet)
    msg = MagicMock()
    msg.topic = topic
    msg.payload = envelope.SerializeToString()
    msg.retain = False
    handler._on_message(None, None, msg)
    return callback


def _encrypted(packet):
    setattr(packet, "from", 0x1234ABCD)
    packet.id = 0x0000BEEF
    packet.encrypted = b"secret"


def _nodeinfo(packet):
    setattr(packet, "from", 0x1234ABCD)
    packet.id = 0x1234
    packet.decoded.portnum = portnums_pb2.NODEINFO_APP


def test_downlink_from_another_client_under_own_id_reaches_radio():
    callback = _deliver("!1234abcd", _encrypted)
    callback.assert_called_once()


def test_unencrypted_downlink_from_another_client_reaches_radio():
    callback = _deliver("!1234abcd", _nodeinfo)
    callback.assert_called_once()


def test_own_uplink_without_echo_conditions_still_dropped():
    callback = _deliver("!mynode", _nodeinfo)
    callback.assert_not_called()


def test_envelope_without_gateway_id_under_own_id_still_dropped():
    callback = _deliver(None, _nodeinfo)
    callback.assert_not_called()


def test_unparsable_payload_under_own_id_still_dropped():
    handler = MQTTHandler(MagicMock(), "mynode")
    callback = MagicMock()
    handler.on_message_callback = callback
    msg = MagicMock()
    msg.topic = "msh/EU_868/2/e/LongFast/!mynode"
    msg.payload = b"\xff\xff\xff not a protobuf"
    msg.retain = False
    handler._on_message(None, None, msg)
    callback.assert_not_called()


def test_own_uplink_with_uppercase_gateway_id_still_dropped():
    callback = _deliver("!MYNODE", _nodeinfo)
    callback.assert_not_called()
