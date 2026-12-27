"""Hasher de contraseñas del proyecto (PERF-01)."""
from django.contrib.auth.hashers import Argon2PasswordHasher


class LightArgon2PasswordHasher(Argon2PasswordHasher):
    """Argon2id con el mínimo recomendado por OWASP (19 MiB, 2 pasadas, 1 hilo).

    El default de Django usa 100 MiB por intento: con 4 hilos en una instancia de
    512 MB, varios logins a la vez podrían agotar la memoria.
    """

    time_cost = 2
    memory_cost = 19456
    parallelism = 1
