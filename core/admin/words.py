from django.contrib import admin, messages
from django.contrib.admin import helpers
from django.contrib.auth.models import User
from django.http import HttpResponseRedirect
from django.shortcuts import render

from category.models import Category
from logs.logger import log_activity
from notifications.models import Notification
from words.models import Comment, CommentVote, REJECTION_REASONS, Word, WordVote

ANONYMOUS_AUTHOR = 'Anonim'
CUSTOM_REASON_VALUE = '__custom__'


@admin.action(description='Mark selected words as Approved')
def make_approved(modeladmin, request, queryset):
    words = ', '.join(queryset.values_list('word', flat=True)[:5])
    updated_count = queryset.update(status='approved')
    log_activity(request, 'admin_word_action', detail=f'Onaylandı ({updated_count}): {words}')
    modeladmin.message_user(request, f"{updated_count} words marked as Approved.")


@admin.action(description='Mark selected words as Pending')
def make_pending(modeladmin, request, queryset):
    words = ', '.join(queryset.values_list('word', flat=True)[:5])
    updated_count = queryset.update(status='pending')
    log_activity(request, 'admin_word_action', detail=f'Beklemeye alındı ({updated_count}): {words}')
    modeladmin.message_user(request, f"{updated_count} words marked as Pending.")


@admin.action(description='Reject selected words (with reason)')
def reject_words(modeladmin, request, queryset):
    words = list(queryset.select_related('user'))

    if 'apply' not in request.POST:
        return render(request, 'admin/words/word/reject_words.html', {
            **modeladmin.admin_site.each_context(request),
            'title': 'Reject words',
            'opts': modeladmin.opts,
            'action_name': 'reject_words',
            'action_checkbox_name': helpers.ACTION_CHECKBOX_NAME,
            'words': words,
            'rejection_reasons': REJECTION_REASONS,
            'custom_reason_value': CUSTOM_REASON_VALUE,
        })

    reason = request.POST.get('rejection_reason', '').strip()
    if reason == CUSTOM_REASON_VALUE:
        reason = request.POST.get('custom_reason', '').strip()

    if not reason:
        modeladmin.message_user(request, "Rejection reason cannot be empty.", level=messages.WARNING)
        return HttpResponseRedirect(request.get_full_path())

    notifications = []
    for word in words:
        word.status = 'rejected'
        word.rejection_reason = reason
        word.save(update_fields=['status', 'rejection_reason'])
        if word.user:
            notifications.append(Notification(
                recipient=word.user,
                notification_type='word_rejected',
                word=word,
                message=reason,
            ))
    Notification.objects.bulk_create(notifications)

    log_activity(request, 'admin_word_action', detail=f'Reddedildi ({len(words)}): {reason}')
    modeladmin.message_user(request, f"{len(words)} word(s) rejected.")
    return HttpResponseRedirect(request.get_full_path())


@admin.action(description='Change Author')
def change_author(modeladmin, request, queryset):
    if 'apply' not in request.POST:
        return render(request, 'admin/words/word/change_author.html', {
            **modeladmin.admin_site.each_context(request),
            'title': 'Change author',
            'opts': modeladmin.opts,
            'action_name': 'change_author',
            'action_checkbox_name': helpers.ACTION_CHECKBOX_NAME,
            'words': queryset.select_related('user'),
            'anonymous_author': ANONYMOUS_AUTHOR,
        })

    new_author_name = request.POST.get('new_author_name', '').strip()

    if not new_author_name:
        modeladmin.message_user(request, "Author name cannot be empty.", level=messages.WARNING)
        return HttpResponseRedirect(request.get_full_path())

    if new_author_name.lower() == ANONYMOUS_AUTHOR.lower():
        new_author = None
        author_label = ANONYMOUS_AUTHOR
    else:
        new_author = User.objects.filter(username__iexact=new_author_name).first()
        if new_author is None:
            modeladmin.message_user(
                request,
                f"No registered user named '{new_author_name}'. Nothing was changed.",
                level=messages.WARNING,
            )
            return HttpResponseRedirect(request.get_full_path())
        author_label = new_author.username

    updated_count = queryset.update(user=new_author)
    log_activity(request, 'admin_word_action', detail=f'Yazar değişti ({updated_count}): {author_label}')
    modeladmin.message_user(request, f"Changed author to '{author_label}' for {updated_count} words.")
    return HttpResponseRedirect(request.get_full_path())


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'order')
    list_editable = ('is_active', 'order')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('order', 'name')


@admin.register(Word)
class WordAdmin(admin.ModelAdmin):
    actions = [make_approved, make_pending, reject_words, change_author]

    list_display = ('word', 'status', 'score', 'user', 'timestamp')
    list_filter = ('status', 'categories', 'timestamp')
    search_fields = ('word', 'definition', 'user__username')
    filter_horizontal = ('categories',)


@admin.register(WordVote)
class WordVoteAdmin(admin.ModelAdmin):
    list_display = ('word', 'user', 'value', 'timestamp')
    list_filter = ('value', 'timestamp')
    search_fields = ('word__word', 'user__username')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'word', 'score', 'timestamp')
    search_fields = ('comment', 'user__username')
    list_filter = ('timestamp',)


@admin.register(CommentVote)
class CommentVoteAdmin(admin.ModelAdmin):
    list_display = ('comment', 'user', 'value', 'timestamp')
    list_filter = ('value', 'timestamp')
    search_fields = ('comment__comment', 'user__username')
