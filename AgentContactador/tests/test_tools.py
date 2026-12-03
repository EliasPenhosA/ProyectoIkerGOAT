"""Pruebas de las tools del Contactador con los datos reales de data/ (no llaman al modelo).

Correr desde la raíz:  .venv/bin/python -m unittest discover -s AgentContactador/tests -t .
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from AgentContactador import agent, config

CCT = "15DST0098L"  # Secundaria Técnica "Tlamacazcalli", Ecatepec de Morelos, México


class TestConsultas(unittest.TestCase):
    def test_buscar_escuelas(self):
        r = agent.buscar_escuelas("ecatepec de morelos")
        self.assertEqual(r["status"], "ok")
        self.assertIn(CCT, [e["cct"] for e in agent.buscar_escuelas("Ecatepec de Morelos", limite=100)["escuelas"]])

    def test_municipio_inexistente(self):
        self.assertEqual(agent.buscar_escuelas("Gotham")["status"], "sin_resultados")

    def test_ficha_escuela(self):
        f = agent.ficha_escuela(CCT)
        self.assertEqual(f["cve_mun"], "15033")
        self.assertEqual(f["ambito"], "urbano")
        self.assertTrue(f["correo"].endswith("@example.invalid"))
        self.assertEqual(agent.ficha_escuela("NOEXISTE")["status"], "error")

    def test_contexto_municipio(self):
        r = agent.contexto_municipio("15033")
        self.assertEqual(r["status"], "ok")
        self.assertIsNotNone(r["fecundidad_adolescente_2023"]["tefa_2023"])
        self.assertEqual(agent.contexto_municipio("99999")["status"], "error")

    def test_canales(self):
        canales = {c["canal"] for c in agent.canales_de_contacto(CCT)["canales"]}
        self.assertTrue({"escuela", "supervision", "jefatura", "servicio_amigable"} <= canales)

    def test_programa(self):
        self.assertEqual(agent.consultar_programa("generacion viva")["status"], "ok")
        self.assertEqual(agent.consultar_programa("no existe")["status"], "sin_resultados")


class TestEnviarCorreo(unittest.TestCase):
    def test_envia_y_queda_en_historial(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "BITACORA_PATH", Path(d) / "b.jsonl"):
            r = agent.enviar_correo(CCT, "escuela", "Generación Viva", "Asunto", "Cuerpo")
            self.assertEqual(r["status"], "ok")
            self.assertEqual(r["registro"]["destinatario"], "15dst0098l@example.invalid")
            self.assertEqual(len(agent.historial_contactos(CCT)["registros"]), 1)

    def test_canal_sin_correo_no_escribe(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(config, "BITACORA_PATH", Path(d) / "b.jsonl"):
            self.assertEqual(agent.enviar_correo(CCT, "supervision", "X", "A", "B")["status"], "error")
            self.assertFalse((Path(d) / "b.jsonl").exists())

    def test_envio_requiere_aprobacion(self):
        envio = agent.root_agent.tools[-1]
        self.assertEqual(envio.name, "enviar_correo")
        self.assertTrue(envio._require_confirmation)


if __name__ == "__main__":
    unittest.main()
