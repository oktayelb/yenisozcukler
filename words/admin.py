from django.contrib import admin
from django.contrib import messages
from django.http import HttpResponseRedirect, HttpResponse
from django.template import Template, RequestContext
from django.contrib.admin import helpers
from django.contrib.auth.models import User

from logs.logger import log_activity
from notifications.models import Notification
from .models import Word, WordVote, Category, Comment, CommentVote, ANONYMOUS_AUTHOR, REJECTION_REASONS

# --- Define Actions ---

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
    if 'apply' in request.POST:
        reason = request.POST.get('rejection_reason', '').strip()
        custom = request.POST.get('custom_reason', '').strip()
        final_reason = custom if reason == '__custom__' else reason

        if not final_reason:
            modeladmin.message_user(request, "Rejection reason cannot be empty.", level=messages.WARNING)
            return HttpResponseRedirect(request.get_full_path())

        notifications = []
        for word in queryset:
            word.status = 'rejected'
            word.rejection_reason = final_reason
            word.save(update_fields=['status', 'rejection_reason'])
            if word.user:
                notifications.append(Notification(
                    recipient=word.user,
                    notification_type='word_rejected',
                    word=word,
                    message=final_reason,
                ))
        if notifications:
            Notification.objects.bulk_create(notifications)

        log_activity(request, 'admin_word_action', detail=f'Reddedildi ({queryset.count()}): {final_reason}')
        modeladmin.message_user(request, f"{queryset.count()} word(s) rejected.")
        return HttpResponseRedirect(request.get_full_path())

    reason_options = ''.join(
        f'<option value="{r[0]}">{r[1]}</option>' for r in REJECTION_REASONS
    )

    intermediate_template = Template("""
    {% extends "admin/base_site.html" %}
    {% block content %}
    <div style="max-width: 600px; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
        <h2 style="margin-top:0;">Reject Words</h2>
        <p>You are about to reject <strong>{{ words|length }}</strong> word(s):</p>
        <ul style="background: #f8f8f8; padding: 10px 20px; border-radius: 5px; margin-bottom: 20px;">
            {% for word in words|slice:":5" %}
                <li>{{ word.word }} (by {{ word.display_author }})</li>
            {% endfor %}
            {% if words|length > 5 %}
                <li>... and {{ words|length|add:"-5" }} more.</li>
            {% endif %}
        </ul>
        <form action="" method="post">
            {% csrf_token %}
            <label for="rejection_reason" style="font-weight:bold; display:block; margin-bottom:5px;">Select Reason:</label>
            <select name="rejection_reason" id="rejection_reason" onchange="document.getElementById('custom_reason_box').style.display = this.value === '__custom__' ? 'block' : 'none';"
                    style="padding: 10px; width: 100%; margin-bottom: 15px; border: 1px solid #ccc; border-radius: 4px; font-size: 1rem;">
                """ + reason_options + """
                <option value="__custom__">Özel sebep yaz...</option>
            </select>
            <div id="custom_reason_box" style="display:none; margin-bottom:15px;">
                <textarea name="custom_reason" rows="3" maxlength="300" placeholder="Özel ret sebebi yazın..."
                          style="padding: 10px; width: 100%; border: 1px solid #ccc; border-radius: 4px; font-size: 1rem; box-sizing: border-box;"></textarea>
            </div>
            {% for obj in words %}
                <input type="hidden" name="{{ action_checkbox_name }}" value="{{ obj.pk }}">
            {% endfor %}
            <input type="hidden" name="action" value="reject_words">
            <input type="hidden" name="apply" value="yes">
            <div style="display:flex; gap:10px;">
                <input type="submit" value="Reject" style="background: #e74c3c; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">
                <a href="#" onclick="window.history.back(); return false;" style="padding: 10px 20px; text-decoration: none; color: #666; border: 1px solid #ccc; border-radius: 4px;">Cancel</a>
            </div>
        </form>
    </div>
    {% endblock %}
    """)

    context = RequestContext(request, {
        'words': queryset,
        'action_checkbox_name': helpers.ACTION_CHECKBOX_NAME,
    })
    return HttpResponse(intermediate_template.render(context))


@admin.action(description='Change Author')
def change_author(modeladmin, request, queryset):
    if 'apply' in request.POST:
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

    intermediate_template = Template("""
    {% extends "admin/base_site.html" %}
    {% block content %}
    <div style="max-width: 600px; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
        <h2 style="margin-top:0;">Change Author</h2>
        <p>You are about to change the author of the following <strong>{{ words|length }}</strong> word(s):</p>
        
        <ul style="background: #f8f8f8; padding: 10px 20px; border-radius: 5px; margin-bottom: 20px;">
            {% for word in words|slice:":5" %}
                <li>{{ word.word }} (Current: <strong>{{ word.display_author }}</strong>)</li>
            {% endfor %}
            {% if words|length > 5 %}
                <li>... and {{ words|length|add:"-5" }} more.</li>
            {% endif %}
        </ul>

        <form action="" method="post">
            {% csrf_token %}
            
            <label for="new_author_name" style="font-weight:bold; display:block; margin-bottom:5px;">Username of the New Author:</label>
            
            <input type="text" name="new_author_name" id="new_author_name" placeholder="Type a username..." required
                   style="padding: 10px; width: 100%; margin-bottom: 20px; border: 1px solid #ccc; border-radius: 4px; font-size: 1rem;">
            
            <p style="font-size: 0.9rem; color: #666; margin-top: -15px; margin-bottom: 20px;">
                * Must be a registered username. Type Anonim to remove the author.
            </p>

            {% for obj in words %}
                <input type="hidden" name="{{ action_checkbox_name }}" value="{{ obj.pk }}">
            {% endfor %}
            <input type="hidden" name="action" value="change_author">
            <input type="hidden" name="apply" value="yes">
            
            <div style="display:flex; gap:10px;">
                <input type="submit" value="Update Author" style="background: var(--primary); color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">
                <a href="#" onclick="window.history.back(); return false;" style="padding: 10px 20px; text-decoration: none; color: #666; border: 1px solid #ccc; border-radius: 4px;">Cancel</a>
            </div>
        </form>
    </div>
    {% endblock %}
    """)

    context = RequestContext(request, {
        'words': queryset,
        'action_checkbox_name': helpers.ACTION_CHECKBOX_NAME,
        'site_header': modeladmin.admin_site.site_header,
        'site_title': modeladmin.admin_site.site_title,
    })

    return HttpResponse(intermediate_template.render(context))

# --- Define Admin Classes ---

class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'order')
    list_editable = ('is_active', 'order')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('order', 'name')

class WordAdmin(admin.ModelAdmin):
    actions = [make_approved, make_pending, reject_words, change_author]

    list_display = ('word', 'status', 'score', 'user', 'timestamp')
    list_filter = ('status', 'categories', 'timestamp')
    search_fields = ('word', 'definition', 'user__username')
    filter_horizontal = ('categories',)

class WordVoteAdmin(admin.ModelAdmin):
    list_display = ('word', 'user', 'value', 'timestamp')
    list_filter = ('value', 'timestamp')
    search_fields = ('word__word', 'user__username')


class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'word', 'score', 'timestamp')
    search_fields = ('comment', 'user__username')
    list_filter = ('timestamp',)

class CommentVoteAdmin(admin.ModelAdmin):
    list_display = ('comment', 'user', 'value', 'timestamp')
    list_filter = ('value', 'timestamp')
    search_fields = ('comment__comment', 'user__username')

# --- Register Models ---
admin.site.register(Category, CategoryAdmin)
admin.site.register(Word, WordAdmin)
admin.site.register(WordVote, WordVoteAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(CommentVote, CommentVoteAdmin)
