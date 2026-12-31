from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.widgets import AdminTextareaWidget
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.template.response import TemplateResponse

from instagram.client import InstagramError, UnconfirmedPostError
from instagram.models import InstagramPost, UnsharedWord
from instagram.sharing import AlreadySharedError, share_word, suggest_caption
from share_cards.links import get_post_card_path

MAX_CAPTION_LENGTH = 2200
MAX_HASHTAGS = 30


class ShareForm(forms.Form):
    caption = forms.CharField(
        label='Açıklama',
        required=False,
        max_length=MAX_CAPTION_LENGTH,
        widget=AdminTextareaWidget(attrs={'rows': 12}),
        help_text=f'En çok {MAX_CAPTION_LENGTH} karakter ve {MAX_HASHTAGS} etiket. Boş bırakabilirsiniz.',
    )

    def clean_caption(self):
        caption = self.cleaned_data['caption'].replace('\r\n', '\n')
        if caption.count('#') > MAX_HASHTAGS:
            raise forms.ValidationError(f'Instagram en çok {MAX_HASHTAGS} etikete izin veriyor.')
        return caption


@admin.register(UnsharedWord)
class UnsharedWordAdmin(admin.ModelAdmin):
    list_display = ('word', 'definition', 'score', 'timestamp')
    list_filter = ('categories',)
    search_fields = ('word', 'definition')
    ordering = ('-score', '-timestamp')
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(status='approved', instagram_post=None)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        if not self.has_change_permission(request):
            raise PermissionDenied

        word = self.get_queryset(request).filter(pk=object_id).first()
        if word is None:
            messages.warning(request, 'Bu sözcük zaten paylaşılmış ya da yayında değil.')
            return redirect('admin:instagram_unsharedword_changelist')

        if request.method == 'POST':
            form = ShareForm(request.POST)
            if form.is_valid() and self._share(request, word, form):
                return redirect('admin:instagram_unsharedword_changelist')
        else:
            form = ShareForm(initial={'caption': suggest_caption(word)})

        return TemplateResponse(request, 'admin/instagram/unsharedword/share.html', {
            **self.admin_site.each_context(request),
            'title': f'{word.word} sözcüğünü paylaş',
            'opts': self.opts,
            'form': form,
            'word': word,
            'card_path': get_post_card_path(word),
            'is_connected': bool(settings.INSTAGRAM_ACCESS_TOKEN),
        })

    def _share(self, request, word, form):
        try:
            share_word(word, form.cleaned_data['caption'])
        except InstagramError as error:
            form.add_error(None, str(error))
            return False
        except AlreadySharedError:
            messages.warning(request, f'"{word.word}" zaten paylaşıldı.')
        except UnconfirmedPostError:
            messages.warning(request, (
                f'Instagram "{word.word}" gönderisini onaylamadı, ama paylaşılmış olabilir. Hesaba bakın. '
                'Gönderi yoksa "Paylaşılanlar"dan kaydını silip yeniden deneyin.'
            ))
        else:
            messages.success(request, f'"{word.word}" Instagram\'da paylaşıldı.')
        return True


@admin.register(InstagramPost)
class InstagramPostAdmin(admin.ModelAdmin):
    list_display = ('word', 'shared_at', 'is_confirmed')
    search_fields = ('word__word', 'caption')
    list_select_related = ('word',)
    fieldsets = [
        (None, {
            'fields': ['word', 'caption', 'shared_at', 'media_id'],
            'description': (
                'Bu kaydı silmek Instagram\'daki gönderiyi silmez. '
                'Sözcük yeniden "Paylaşılacak sözcükler" listesine girer.'
            ),
        }),
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description='Instagram onayladı', boolean=True)
    def is_confirmed(self, post):
        return bool(post.media_id)
