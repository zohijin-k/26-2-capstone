"""Candidate readiness precondition control; assertions/product untouched."""
import asyncio
import time


def pytest_runtest_call(item):
    if item.name != 'test_server_side_cancellation_stops_the_read_and_cleans_up_before_the_request_ends':
        return
    from demo.backend import ocr_gate

    async def actually_reading(seconds=15):
        deadline = time.monotonic() + seconds
        while True:
            status = ocr_gate.status()
            if status['reading'] and (status['mode'] != 'process' or status['worker'] == 'reading'):
                return
            assert time.monotonic() < deadline, 'the actual read did not start in time'
            await asyncio.sleep(.01)

    item.funcargs['monkeypatch'].setattr(item.module, '_reading', actually_reading)
