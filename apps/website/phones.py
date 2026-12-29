"""Teléfonos escritos a mano en el formulario de contacto → enlaces tel: y wa.me (DASH-12c)."""
import re


def _international(raw):
    """Dígitos con código de país, o '' si no se reconoce. Sin código se asume Chile (56)."""
    raw = (raw or '').strip()
    digits = re.sub(r'\D', '', raw)
    if raw.startswith('+') or digits.startswith('00'):
        if not raw.startswith('+'):
            digits = digits[2:]
        return digits if 8 <= len(digits) <= 15 else ''
    if len(digits) == 11 and digits.startswith('56'):
        return digits
    digits = digits.lstrip('0')
    if len(digits) == 9:
        return f'56{digits}'
    if len(digits) == 8:  # celular escrito sin el 9 inicial
        return f'569{digits}'
    return ''


def whatsapp_number(raw):
    """Número para wa.me, o '' si no sirve (en Chile, solo celulares: 56 9 XXXX XXXX)."""
    number = _international(raw)
    if number.startswith('56') and not re.fullmatch(r'569\d{8}', number):
        return ''
    return number


def tel_number(raw):
    """Número para tel:, o '' si no parece un teléfono."""
    number = _international(raw)
    if number:
        return f'+{number}'
    digits = re.sub(r'\D', '', raw or '')
    return digits if 7 <= len(digits) <= 15 else ''
