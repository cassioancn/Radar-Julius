"""Smoke tests verifying st.navigation router and all 7 Radar Julius views render cleanly."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ["DATABASE_URL"] = f"sqlite:///{(PROJECT_ROOT / 'radar_julius.db').as_posix()}"

from streamlit.testing.v1 import AppTest

from components.ui import fmt_brl


class TestRadarJuliusUI(unittest.TestCase):
    def test_fmt_brl(self):
        self.assertEqual(fmt_brl(1234.5), "R$ 1.234,50")
        self.assertEqual(fmt_brl(0), "R$ 0,00")

    def test_navigation_and_all_seven_views_render_cleanly(self):
        mock_geo = {
            "center": {"lat": -29.86139, "lon": -51.17917},
            "markets": [
                {
                    "name": "Super Rissul Esteio",
                    "distance_km": 1.2,
                    "has_online_scraper": True,
                    "online_status": "Online integrado",
                    "street": "Av. Presidente Vargas",
                    "neighborhood": "Centro",
                    "city": "Esteio",
                    "lat": -29.86,
                    "lon": -51.18,
                    "maps_url": "https://maps.google.com/?q=-29.86,-51.18",
                }
            ],
            "summary": {
                "total": 1,
                "online_integrated": 1,
                "physical_only": 0,
                "cities_covered": ["Esteio"],
            },
        }
        mock_coupons = [
            {
                "store": "Mercado Livre",
                "category": "Geral",
                "badge": "Verificado",
                "title": "10% OFF em eletrônicos",
                "rules": "Válido em compras acima de R$ 200",
                "discount": "10% OFF",
                "code": "JULIUS10",
                "url": "https://www.mercadolivre.com.br",
                "color": "#10B981",
            }
        ]

        with (
            patch("geo.locator.discover_nearby_supermarkets", return_value=mock_geo),
            patch("scrapers.coupons.coupon_manager.get_all_coupons", return_value=mock_coupons),
        ):
            at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
            self.assertFalse(at.exception, f"Default view failed: {at.exception}")

            views = [
                "views/cesto.py",
                "views/varejo.py",
                "views/cupons.py",
                "views/monitor.py",
                "views/whatsapp.py",
                "views/mercados_proximos.py",
            ]
            for rel in views:
                self.assertTrue((PROJECT_ROOT / rel).exists(), f"Missing view: {rel}")
                at = at.switch_page(rel).run()
                self.assertFalse(at.exception, f"View {rel} raised exception: {at.exception}")


if __name__ == "__main__":
    unittest.main()
