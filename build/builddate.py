# -*- coding: utf-8 -*-
"""The one place that says what day this build is.

Main, 23 Dec: the footer date is not the content date, and it must not be a value baked into a
template. Every writer that stamps a build date asks this module, so the footer, the head and the
gate can never disagree.
"""
import datetime

MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
          'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def build_date():
    try:
        from zoneinfo import ZoneInfo
        today = datetime.datetime.now(ZoneInfo('Africa/Cairo')).date()
    except Exception:
        today = datetime.date.today()
    return '%d %s %d' % (today.day, MONTHS[today.month - 1], today.year)


def build_line():
    """Nothing. Main, 24 Dec: the build stamp is on every page every day, tells a reader
    nothing, and was the single source of 1,450 phantom "changed" pages in the IndexNow ping."""
    return ''

BUILDLINE = '<div class="wrap"><p class="buildline">آخر بناء: [^<]*</p></div>' 
