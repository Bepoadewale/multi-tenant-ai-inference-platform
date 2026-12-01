from scripts.gpu_ec2_cancel_stream import active_requests, cancelled_requests, is_content_event


def test_active_requests_reads_customer_support_gauge():
    metrics = (
        "# HELP inference_gateway_active_requests Active requests\n"
        'inference_gateway_active_requests{tenant="customer-support"} 2\n'
        'inference_gateway_active_requests{tenant="research"} 1\n'
    )

    assert active_requests(metrics) == 2


def test_active_requests_defaults_to_zero_when_series_is_absent():
    assert active_requests("# no matching gauge\n") == 0


def test_cancelled_request_counter_uses_cancelled_outcome():
    metrics = (
        'inference_gateway_requests_total{tenant="customer-support",model="chat-default",outcome="success"} 2\n'
        'inference_gateway_requests_total{tenant="customer-support",model="chat-default",outcome="cancelled"} 3\n'
    )

    assert cancelled_requests(metrics) == 3


def test_cancelled_request_counter_does_not_depend_on_label_order():
    metrics = (
        'inference_gateway_requests_total{outcome="cancelled",'
        'tenant="customer-support",model="chat-default"} 4\n'
        'inference_gateway_requests_total{outcome="success",'
        'tenant="customer-support",model="chat-default"} 9\n'
    )

    assert cancelled_requests(metrics) == 4


def test_cancelled_request_counter_ignores_other_series_and_parses_escaped_labels():
    metrics = (
        'inference_gateway_requests_total{tenant="customer-support",'
        'model="chat-default\\\"canary",outcome="cancelled"} 99\n'
        'inference_gateway_requests_total{tenant="customer-support",'
        'model="chat-default",outcome="cancelled",region="us-east-1"} 5\n'
    )

    assert cancelled_requests(metrics) == 5


def test_terminal_sse_event_is_not_counted_as_cancellable_content():
    terminal = b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n'
    done = b"data: [DONE]\n"

    assert not is_content_event(terminal)
    assert not is_content_event(done)


def test_nonempty_content_sse_event_is_cancellable():
    content = b'data: {"choices":[{"delta":{"content":"x"},"finish_reason":null}]}\n'

    assert is_content_event(content)
