from django.contrib import admin
from django.shortcuts import redirect

from logs.logger import log_activity


class AdminSiteWithoutLoginForm(admin.AdminSite):
    def login(self, request, extra_context=None):
        return redirect('/')

    def logout(self, request, extra_context=None):
        log_activity(request, user=request.user)
        return super().logout(request, extra_context)
