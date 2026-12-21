"""Lectura de los registros horarios de Foners."""
import pandas as pd

GASES = ['NO2', 'NO', 'O3', 'CO', 'SO2']
CAMPOS = ['FECHA_HI', 'PERIODO_HI']
for gas in GASES:
    CAMPOS.extend([gas + '_HI', 'FL_' + gas])


def leer_xls_windows(ruta):
    """Alternativa local para equipos con Microsoft ACE y sin xlrd."""
    import win32com.client

    conexion = win32com.client.Dispatch('ADODB.Connection')
    conexion.Open(f"Provider=Microsoft.ACE.OLEDB.12.0;Data Source={ruta.resolve()};"
                  "Extended Properties='Excel 8.0;HDR=YES;IMEX=1'")
    try:
        hojas = conexion.OpenSchema(20).GetRows()[2]
        hoja = next(h.strip("'") for h in hojas if h.strip("'").endswith('$'))
        consulta = f"SELECT {', '.join(CAMPOS)} FROM [{hoja}]"
        columnas = conexion.Execute(consulta)[0].GetRows()
        datos = dict(zip(CAMPOS, columnas))
        datos['FECHA_HI'] = [v.strftime('%Y-%m-%d') if v else None for v in columnas[0]]
        datos['PERIODO_HI'] = [getattr(v, 'hour', v) for v in columnas[1]]
        return pd.DataFrame(datos)
    finally:
        conexion.Close()


def leer_tabla(ruta):
    try:
        return pd.read_excel(ruta, usecols=CAMPOS)
    except ImportError:
        if ruta.suffix != '.xls':
            raise
        return leer_xls_windows(ruta)

