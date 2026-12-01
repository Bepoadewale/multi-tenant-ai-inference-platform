from scripts.gpu_ec2_cancel_stream import active_requests


def test_active_requests_reads_customer_support_gauge():
    metrics = (
        '# HELP inference_gateway_active_requests Active requests\n'
        'inference_gateway_active_requests{tenant="customer-support"} 2\n'
        'inference_gateway_active_requests{tenant="research"} 1\n'
    )

    assert active_requests(metrics) == 2


def test_active_requests_defaults_to_zero_when_series_is_absent():
    assert active_requests("# no matching gauge\n") == 0
