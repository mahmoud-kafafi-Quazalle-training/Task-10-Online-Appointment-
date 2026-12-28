from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


async def handle_not_found(request, error):
    return JSONResponse({"detail": str(error)}, status_code=404)


async def handle_conflict(request, error):
    return JSONResponse({"detail": str(error)}, status_code=409)


async def handle_invalid_input(request, error):
    return JSONResponse({"detail": str(error)}, status_code=422)


async def handle_forbidden(request, error):
    return JSONResponse({"detail": str(error)}, status_code=403)


async def handle_database_error(request, error):
    return JSONResponse({"detail": "Database operation failed."}, status_code=500)


async def handle_validation_error(request, error):
    # FastAPI's default 422 payload echoes invalid input, including passwords.
    details = [{key: value for key, value in issue.items() if key != "input"} for issue in error.errors()]
    return JSONResponse({"detail": jsonable_encoder(details)}, status_code=422)


async def handle_unauthorized(request, error):
    return JSONResponse(
        {"detail": str(error)},
        status_code=401,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def handle_token_configuration(request, error):
    return JSONResponse({"detail": str(error)}, status_code=503)
