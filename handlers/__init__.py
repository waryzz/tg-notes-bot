from aiogram import Router
from .main import rt as main_rt 
from .notes import rt as notes_rt 
from .search import rt as search_rt 
from .stats import rt as stats_rt
from .archive import rt as archive_rt


router = Router()

router.include_router(main_rt)
router.include_router(notes_rt)
router.include_router(search_rt)
router.include_router(stats_rt)
router.include_router(archive_rt)