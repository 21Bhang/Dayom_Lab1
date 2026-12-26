CHAT = "/api/v1/chat"
HEALTH = "/api/v1/health"
CATALOG = "/api/v1/models"
NAME = "Dayom Nuer"


def error(message):
    return {"error": message}


def health(service):
    return {"ready": bool(service.models), "name": NAME}


def catalog(service):
    return {"models": service.catalog()}


READ = {HEALTH: health, CATALOG: catalog}


def missing():
    return 404, error("Unknown endpoint")


def get(service, path):
    if path not in READ:
        return missing()
    return 200, READ[path](service)


def post(service, path, data):
    if path != CHAT:
        return missing()
    return 200, service.complete(data)
