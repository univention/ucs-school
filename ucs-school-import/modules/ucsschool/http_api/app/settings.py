# -*- coding: utf-8 -*-
#
# Univention UCS@school
#
# SPDX-FileCopyrightText: 2017-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

"""
Django settings file that gets its content from
/etc/ucsschool-import/settings.py
"""

from importlib.util import module_from_spec, spec_from_file_location

settings_path = "/etc/ucsschool-import/settings.py"

spec = spec_from_file_location("settings", settings_path)
if spec is None or spec.loader is None:
    raise ImportError(f"Cannot load the settings from {settings_path!r}")
res = module_from_spec(spec)
spec.loader.exec_module(res)

globals().update({k: v for k, v in res.__dict__.items() if k.isupper()})
