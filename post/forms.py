
from django import forms
from django.core.exceptions import ValidationError
from post.models import Post, Tag, BannerAd

class NarrativeBuilderForm(forms.ModelForm):
    
    caption = forms.CharField(widget=forms.Textarea(attrs={
        'rows': '2',
        'class': 'textarea headline-input',
        'style': (
            'font-size: 25px;'
            'font-family: Georgia, Times, "Times New Roman", serif;'
            'font-weight: 400;'
            'line-height: 1.25;'
            'letter-spacing: -0.8px;'
            'color: #1B1B1B;'
            'border: none;'
            'box-shadow: none;'
            'background: transparent;'
            'padding-left: 0;'
            'padding-right: 0;'
            'resize: none;'
        ),
        'class': 'textarea', 
        'placeholder': 'Write your headline...'
        }), required=True)

    content = forms.CharField(widget=forms.Textarea(attrs={
        'rows': '12',
        'style': (
            'font-size: 16px;' 
            'font-family: Georgia, Times, "Times New Roman", serif;'
            'border: none;'
            'box-shadow: none;'
            'background: transparent;'
            'padding-left: 0;'
            'padding-right: 0;'
            'resize: none;'
        ),
        'class': 'textarea', 
        'placeholder': 'Ensure your narrative is at least 200 words in length'
        }), required=True)

    tag = forms.CharField(required=False, widget=forms.HiddenInput())
        
    
    link1 = forms.URLField(widget=forms.TextInput(attrs={
        'style': 'font-size: 13px; font-family: consolas; color: #000;',
        'class': 'input is-medium',
        'placeholder': '🔗 Paste social link here (e.g., Instagram, TikTok, X...)'
        }), required=True)

    link2 = forms.URLField(widget=forms.TextInput(attrs={
        'style': 'font-size: 13px; font-family: consolas;',
        'class': 'input is-medium',
        'placeholder': '+ Add second link (optional)'
        }), required=False)        

    picture = forms.ImageField(required=True)
    tiktok_cover1 = forms.ImageField(required=False)
    tiktok_cover2 = forms.ImageField(required=False)

    class Meta:
        model = Post
        fields = ('caption', 'content', 'tag', 'link1', 'link2', 'picture', 'tiktok_cover1', 'tiktok_cover2')

    def _clean_embed_link(self, value):
        from urllib.parse import urlparse
        if not value:
            return value
        host = (urlparse(value).hostname or '').lower()
        supported = ('instagram.com', 'instagr.am', 'tiktok.com', 'youtube.com', 'youtu.be', 'twitter.com', 'x.com')
        if not any(host == h or host.endswith('.' + h) for h in supported):
            raise forms.ValidationError("Please paste a link from Instagram, TikTok, X or YouTube.")
        if 'tiktok.com' in host:
            value = value.split('?')[0].split('#')[0]
        return value

    def clean_link1(self):
        return self._clean_embed_link(self.cleaned_data.get('link1'))

    def clean_link2(self):
        return self._clean_embed_link(self.cleaned_data.get('link2'))





    def __init__(self, *args, **kwargs):
        # Detect special flag to skip image requirement
        allow_missing_picture = kwargs.pop('allow_missing_picture', False)
        super().__init__(*args, **kwargs)

        if allow_missing_picture:
            self.fields['picture'].required = False





    def clean_content(self):
        content = self.cleaned_data.get('content')
        if content:
            word_count = len(content.split())
            if word_count < 250:
                raise ValidationError(f"Content must be at least 250 words (currently {word_count}).")
        return content

    def clean_tag(self):
        tag_title = self.cleaned_data['tag'].strip()
        if tag_title.startswith('#'):
            tag_title = tag_title[1:]
        tag_obj, created = Tag.objects.get_or_create(title=tag_title)
        return tag_obj

    def clean_tag(self):
        tag_title = self.cleaned_data.get('tag', '').strip()
        if not tag_title:
            return None
        if tag_title.startswith('#'):
            tag_title = tag_title[1:]
        tag_obj, created = Tag.objects.get_or_create(title=tag_title)
        return tag_obj

    def save(self, commit=True):
        instance = super().save(commit=False)
        # cleaned_data['tag'] is now a Tag instance from clean_tag()
        instance.tag = self.cleaned_data['tag']

        if commit:
            instance.save()

        return instance


    from post.models import Post, Tag, BannerAd

class BannerAdForm(forms.ModelForm):
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'input',
            'placeholder': 'Describe your product or service in one sentence...',
            'rows': 3,
        }),
        required=True
    )
    image = forms.ImageField(required=True)

    class Meta:
        model = BannerAd
        fields = ('image', 'description')




