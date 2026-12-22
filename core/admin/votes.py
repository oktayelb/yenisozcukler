from django.contrib import admin

from votes.models import Vote


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'word', 'comment', 'value', 'timestamp')
    list_filter = ('value', 'timestamp')
    list_select_related = ('user', 'word', 'comment__user')
    search_fields = ('word__word', 'comment__comment', 'user__username')
