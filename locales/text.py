from .ru import LEXICON_RU
from .en import LEXICON_EN

LEXICON = {
	"ru": LEXICON_RU,
	"en": LEXICON_EN
}


def get_text(key: str, lang: str = "ru", **kwargs) -> str: 
	texts = LEXICON.get(lang, LEXICON_RU)