from inventario.models import TipoPosicion


def generar_posiciones_para_equipo(equipo):
    if not equipo.numero_filas or not equipo.numero_columnas:
        return 0

    creadas = 0

    for fila in range(1, equipo.numero_filas + 1):
        for columna in range(1, equipo.numero_columnas + 1):
            _, creado = TipoPosicion.objects.get_or_create(
                equipo_almacenamiento_fk=equipo,
                fila=str(fila),
                columna=str(columna),
                defaults={
                    "ocupada": False
                }
            )

            if creado:
                creadas += 1

    return creadas