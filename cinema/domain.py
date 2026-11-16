SEATS = tuple(f"{row}{col}" for row in "ABCDEF" for col in range(1, 9))


class SeatConflict(Exception):
    pass


def validate_reservation(data):
    if not isinstance(data, dict):
        raise ValueError("Envie um objeto JSON.")
    name, seat = data.get("name"), data.get("seat")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
        raise ValueError("Informe um nome com até 80 caracteres.")
    if not isinstance(seat, str) or seat not in SEATS:
        raise ValueError("Assento inválido.")
    return name.strip(), seat
