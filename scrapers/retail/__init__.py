# Retail scrapers
from .google_shopping import GoogleShoppingScraper
from .kabum import KabumScraper
from .vtex_retail import (
    VTEXRetailScraper,
    CarrefourRetailScraper,
    WebcontinentalScraper,
    QueroQueroScraper,
    BenoitScraper,
    LojasMMScraper,
    AngeloniEletroScraper,
    BemolScraper,
    ElectroluxOficialScraper,
    BrastempOficialScraper,
    ConsulOficialScraper,
    PolishopScraper,
)
from .buscape import BuscapeScraper
from .mercadolivre import MercadoLivreScraper
from .amazon import AmazonScraper
from .magalu import MagaluScraper
from .shopee import ShopeeScraper

__all__ = [
    "GoogleShoppingScraper",
    "KabumScraper",
    "VTEXRetailScraper",
    "CarrefourRetailScraper",
    "WebcontinentalScraper",
    "QueroQueroScraper",
    "BenoitScraper",
    "LojasMMScraper",
    "AngeloniEletroScraper",
    "BemolScraper",
    "ElectroluxOficialScraper",
    "BrastempOficialScraper",
    "ConsulOficialScraper",
    "PolishopScraper",
    "BuscapeScraper",
    "MercadoLivreScraper",
    "AmazonScraper",
    "MagaluScraper",
    "ShopeeScraper",
]
