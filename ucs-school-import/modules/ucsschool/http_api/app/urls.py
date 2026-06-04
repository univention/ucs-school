# -*- coding: utf-8 -*-
#
# Univention UCS@school
#
# SPDX-FileCopyrightText: 2017-2026 Univention GmbH
# SPDX-License-Identifier: AGPL-3.0-only

"""URLs"""

from __future__ import unicode_literals

from django.contrib import admin
from django.urls import include, re_path
from rest_framework import routers

# from rest_framework.documentation import include_docs_urls  # DRF >= 3.6.0
from ..import_api import views

router = routers.DefaultRouter()
router.register(r"roles", views.RoleViewSet)
router.register(r"schools", views.SchoolViewSet)
router.register(r"imports/users", views.UserImportJobViewSet)

urlpatterns = [
    # re_path(r'^docs/', include_docs_urls(title='UCS@school import API'))
    re_path(r"^admin/", admin.site.urls),
    re_path(r"^api-auth/", include("rest_framework.urls", namespace="rest_framework")),
    # URLs for hyperlinked relationships from imports/users/<ID>/<log|pass|sum>/ back to
    # imports/users/<ID>/
    re_path(
        r"^(?P<version>(v1))/imports/users/(?P<pk>\d+)/logfile/",
        views.LogFileViewSet.as_view({"get": "retrieve"}),
        name="logfile-detail",
    ),
    re_path(
        r"^(?P<version>(v1))/imports/users/(?P<pk>\d+)/passwords/",
        views.PasswordsViewSet.as_view({"get": "retrieve"}),
        name="passwordsfile-detail",
    ),
    re_path(
        r"^(?P<version>(v1))/imports/users/(?P<pk>\d+)/summary/",
        views.SummaryViewSet.as_view({"get": "retrieve"}),
        name="summaryfile-detail",
    ),
    re_path(r"^(?P<version>(v1))/", include(router.urls)),
]
