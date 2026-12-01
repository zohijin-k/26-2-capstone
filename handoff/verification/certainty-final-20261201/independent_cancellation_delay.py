"""Deterministic outer-gate vs actual-worker readiness control; product untouched.

Load only for test_server_side_cancellation... through -p. A bounded 0.6s
synthetic durability preparation delay makes the pre-send window observable.
"""
import time


def pytest_runtest_call(item):
    if item.name != 'test_server_side_cancellation_stops_the_read_and_cleans_up_before_the_request_ends':
        return
    from demo.backend import upload_journal
    original = upload_journal.durable

    def delayed(path, top):
        time.sleep(.6)
        return original(path, top)

    item.funcargs['monkeypatch'].setattr(upload_journal, 'durable', delayed)
