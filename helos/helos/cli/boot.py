from helos.kernel.boot import boot as _boot

def boot(profile: str | None = None) -> dict:
    return _boot()
