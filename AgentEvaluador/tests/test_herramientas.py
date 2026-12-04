"""Pruebas de las herramientas del Evaluador con los datos reales de data/ (no llaman al modelo).

Correr desde la raíz:  .venv/bin/python -m unittest discover -s AgentEvaluador/tests -t .
Escuelas reales del formato 911.
"""
import unittest

from AgentEvaluador import herramientas as h
from data_sources import conapo, salud, sep
from data_sources.base import estado_canonico

ALTA = "07DST0038O"          # Sec. Técnica 38, Bochil (07013), Chiapas: necesidad alta, sin cobertura
CON_COBERTURA = "01DST0016I"  # Sec. Técnica 16, Asientos (01002): percentil 0.69 → alta, baja a media
BAJA = "07DST0051I"           # Mezcalapa (07124): TEFA baja y sin marginación 2015 → baja
PRIMARIA = "05PPR0215X"       # primaria del 911 → fuera de alcance
SIN_TEFA = "02DST0006A"       # San Felipe (02007): CONAPO no da TEFA → requiere información


class TestReglasPuras(unittest.TestCase):
    def test_cct_se_normaliza_y_se_lee_el_nivel(self):
        self.assertEqual(sep.normalizar_cct(" 07dpr-0001x "), "07DPR0001X")
        self.assertEqual(h._nivel_por_cct("07DPR0001X"), "primaria")
        self.assertEqual(h._nivel_por_cct("07DTV0003K"), "secundaria")
        self.assertEqual(h._nivel_por_cct("20ECB0001Z"), "bachillerato")
        self.assertIsNone(h._nivel_por_cct("XYZ"))

    def test_nivel_declarado_acepta_sinonimos(self):
        self.assertEqual(h._normalizar_nivel("Secundaria Técnica"), "secundaria")
        self.assertEqual(h._normalizar_nivel("Prepa"), "bachillerato")
        for texto in ("CONALEP", "CBTIS 45", "COBACH", "nivel medio superior", "CECyTE"):
            self.assertEqual(h._normalizar_nivel(texto), "bachillerato", texto)
        self.assertEqual(h._normalizar_nivel("otra cosa"), "")

    def test_comparar_declarado(self):
        esc = {"cve_mun": "07013", "nivel": "secundaria", "alumnos": 801, "tiene_internet": None}
        self.assertEqual(len(h._comparar_declarado(esc, "07001", "bachillerato", 2000, "sí")), 3)
        self.assertEqual(h._comparar_declarado(esc, "7013", "Secundaria", 790, "no"), [])
        # Sin matrícula en la SEP no se compara alumnos; internet nunca (la SEP no lo informa).
        self.assertEqual(h._comparar_declarado({**esc, "alumnos": 0}, "", "", 5, "si"), [])

    def test_clasificar_reglas(self):
        esc = {"cct": "X", "nivel": "secundaria", "cve_mun": "07013", "alumnos": 100}
        mun = {"cve_mun": "07013", "tef_adolescente": 94.6, "grado_marginacion": "Alto"}
        srv = [{"tipo": "Servicio Amigable", "nombre": "CS", "institucion": "Secretaría de Salud"}]
        self.assertEqual(h._clasificar({**esc, "nivel": "primaria"}, mun, 0.9, [], [])["veredicto"],
                         "FUERA_DE_ALCANCE")
        self.assertEqual(h._clasificar(esc, mun, 0.9, [], ["x"])["veredicto"], "DISCREPANCIA")
        self.assertEqual(h._clasificar(esc, {**mun, "tef_adolescente": None}, None, [], [])["veredicto"],
                         "REQUIERE_INFORMACION")
        self.assertEqual(h._clasificar(esc, mun, 0.9, srv, [])["prioridad"], "media")   # baja un escalón
        self.assertEqual(h._clasificar(esc, mun, 0.5, srv, [])["prioridad"], "baja")
        self.assertEqual(h._clasificar(esc, mun, 0.9, [], [])["prioridad"], "alta")
        self.assertEqual(h._clasificar(esc, mun, 0.5, [], [])["prioridad"], "media")


class TestDatosReales(unittest.TestCase):
    def test_estados_canonicos(self):
        self.assertEqual(estado_canonico("Coahuila de Zaragoza"), "Coahuila")
        self.assertEqual(estado_canonico("Estado de México"), "México")
        self.assertEqual(estado_canonico("CDMX"), "Ciudad de México")
        self.assertEqual(estado_canonico("Gotham"), "")

    def test_municipio_une_conapo_y_marginacion(self):
        m = conapo.municipio("07013")
        self.assertEqual((m["municipio"], m["estado"], m["grado_marginacion"]), ("Bochil", "Chiapas", "Alto"))
        self.assertGreater(m["tef_adolescente"], 90)

    def test_servicios_amigables_ligados_por_estado_y_nombre(self):
        self.assertGreater(sum(len(salud.servicios_de_municipio(c)) for c in conapo.municipios()), 3000)
        self.assertTrue(h.cobertura_gobierno("01002")["tiene_cobertura"])
        self.assertFalse(h.cobertura_gobierno("07013")["tiene_cobertura"])
        self.assertEqual(h.cobertura_gobierno("99999")["status"], "error")
        r = h.buscar_centros_amigables("asientos", "Aguascalientes")
        self.assertEqual(r["status"], "ok")
        self.assertNotIn("telefono", r["resultados"][0])   # sin datos de contacto

    def test_evaluar_solicitud_prioridades(self):
        r = h.evaluar_solicitud(ALTA)
        self.assertEqual((r["veredicto"], r["prioridad"], r["municipio"]["cve_mun"]), ("ATENDER", "alta", "07013"))
        self.assertTrue(r["datos_911"])
        c = h.evaluar_solicitud(CON_COBERTURA)
        self.assertEqual((c["veredicto"], c["prioridad"]), ("ATENDER", "media"))
        self.assertTrue(any("Servicio Amigable" in m for m in c["motivos"]))
        self.assertEqual(h.evaluar_solicitud(BAJA)["prioridad"], "baja")

    def test_evaluar_solicitud_otros_veredictos(self):
        self.assertEqual(h.evaluar_solicitud(PRIMARIA)["veredicto"], "FUERA_DE_ALCANCE")
        self.assertEqual(h.evaluar_solicitud(" 07dpr0001x ")["veredicto"], "FUERA_DE_ALCANCE")
        self.assertEqual(h.evaluar_solicitud("07EST9999Z")["veredicto"], "REQUIERE_INFORMACION")
        self.assertEqual(h.evaluar_solicitud("XYZ")["veredicto"], "REQUIERE_INFORMACION")
        self.assertEqual(h.evaluar_solicitud(SIN_TEFA)["veredicto"], "REQUIERE_INFORMACION")
        self.assertEqual(h.evaluar_solicitud("")["status"], "error")

    def test_discrepancia_se_escala_e_internet_no_se_verifica(self):
        r = h.evaluar_solicitud(ALTA, nivel_declarado="bachillerato", alumnos_declarados=3000)
        self.assertEqual((r["veredicto"], r["prioridad"]), ("DISCREPANCIA", None))
        self.assertEqual(h.evaluar_solicitud(ALTA, cve_mun_declarado="07001")["veredicto"], "DISCREPANCIA")
        ok = h.evaluar_solicitud(ALTA, cve_mun_declarado="Bochil", nivel_declarado="Secundaria Técnica",
                                 alumnos_declarados=800, internet_declarado="sí")
        self.assertEqual(ok["veredicto"], "ATENDER")
        self.assertTrue(any("no verificable" in m for m in ok["motivos"]))

    def test_priorizar_solicitudes(self):
        r = h.priorizar_solicitudes(f"{BAJA}; {PRIMARIA}\n{ALTA}, {CON_COBERTURA}, {ALTA}")
        self.assertEqual([s["cct"] for s in r["solicitudes"]], [ALTA, CON_COBERTURA, BAJA, PRIMARIA])
        self.assertEqual(r["resumen"], {"ATENDER": 3, "FUERA_DE_ALCANCE": 1})

    def test_ranking_excluye_cobertura_y_sin_escuelas(self):
        r = h.municipios_sin_cobertura("Chiapas", top_n=5)
        self.assertEqual(r["status"], "ok")
        self.assertTrue(all(not m["cobertura_gobierno"] and m["n_escuelas"] > 0 for m in r["municipios"]))
        puntajes = [m["puntaje_prioridad"] for m in r["municipios"]]
        self.assertEqual(puntajes, sorted(puntajes, reverse=True))
        self.assertGreater(r["descartados_sin_escuelas"], 0)

    def test_ficha_para_experto(self):
        f = h.ficha_para_experto("7013")
        for k in ("n_escuelas", "n_alumnos", "escuelas_con_internet", "programas_gobierno", "escuelas_objetivo"):
            self.assertIn(k, f)
        self.assertEqual(f["escuelas_con_internet"], -1)      # la SEP no informa conectividad
        self.assertIsNone(f["escuelas_objetivo"][0]["tiene_internet"])
        self.assertEqual(f["embarazo_infantil_estado"]["estado"], "Chiapas")
        e = h.ficha_para_experto("07013", ALTA)
        self.assertEqual((e["n_escuelas"], e["n_alumnos"]), (1, 801))
        self.assertEqual(h.ficha_para_experto("07001", ALTA)["status"], "error")

    def test_no_expone_datos_de_contacto(self):
        texto = str([h.escuelas_municipio("07013"), h.ficha_para_experto("07013"),
                     h.evaluar_solicitud(ALTA), h.buscar_centros_amigables("Bochil")])
        self.assertNotIn("@", texto)

    def test_instruccion(self):
        from AgentEvaluador.agent import INSTRUCTION
        for texto in ("evaluar_solicitud", "priorizar_solicitudes", "DISCREPANCIA", "{revision_experto?}",
                      "Escuela solicitante:", "Candidato principal:", "ficha_para_experto",
                      "buscar_centros_amigables"):
            self.assertIn(texto, INSTRUCTION)


class TestModelo(unittest.TestCase):
    def test_evaluador_usa_haiku_y_solo_anthropic(self):
        import config
        from AgentEvaluador.agent import crear_evaluador
        self.assertEqual(crear_evaluador().model.model, config.MODELO_COTIDIANO)
        self.assertEqual(crear_evaluador("e", "experto").model.model, config.MODELO_EXPERTO)
        self.assertTrue(config.MODELO_COTIDIANO.startswith("anthropic/"))
        with self.assertRaises(ValueError):
            config.build_model("gemini")


if __name__ == "__main__":
    unittest.main()
