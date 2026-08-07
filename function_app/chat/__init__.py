import azure.functions as func


def main(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse('{"ok": true}', status_code=200, mimetype="application/json")
