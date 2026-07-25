from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wraps DRF's default handler to guarantee a consistent {"error": ...} shape
    on top of the correct HTTP status code DRF already derives (400/401/403/404/405)."""
    response = exception_handler(exc, context)
    if response is not None:
        if isinstance(response.data, dict) and 'detail' in response.data and len(response.data) == 1:
            response.data = {'error': response.data['detail']}
        else:
            response.data = {'error': response.data}
    return response
