"""Explicit registry of built-in background task handlers.

Task modules register trusted Python callables here. Queue records can only select
one of these known task types; they can never import modules or execute code.
"""
from __future__ import annotations


def register_builtin_handlers() -> None:
    from app.hiring_delivery import register_hiring_delivery_handler
    from app.ranking_tasks import register_candidate_ranking_handler

    register_candidate_ranking_handler()
    register_hiring_delivery_handler()
