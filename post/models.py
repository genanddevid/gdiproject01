from django.db import models
from django.contrib.auth.models import User
import uuid
from django.db.models.signals import post_save
from django.utils.text import slugify
from django.urls import reverse
from django.utils import timezone
from django.conf import settings


def user_directory_path(instance, filename):
    # file will be uploaded to MEDIA_ROOT/user_<id>/<filename>
    return 'user_{0}/{1}'.format(instance.user.id, filename)

# Tag model
class Tag(models.Model):
    title = models.CharField(max_length=75, verbose_name='Tag')
    slug = models.SlugField(null=False, unique=True)

    class Meta:
        verbose_name_plural = 'Tags'

    #def get_absolute_url(self):
        #return reverse('tags', args=[self.slug])
        
    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        return super().save(*args, **kwargs)

def shrink_cover(uploaded_file, max_side=720, quality=80):
    """Turn an uploaded image into a small JPEG."""
    from io import BytesIO
    from PIL import Image, ImageFile, ImageOps
    from django.core.files.base import ContentFile

    # Some phone screenshots are missing a few bytes at the end; accept them.
    ImageFile.LOAD_TRUNCATED_IMAGES = True

    uploaded_file.seek(0)
    img = Image.open(uploaded_file)
    img = ImageOps.exif_transpose(img).convert('RGB')
    img.thumbnail((max_side, max_side))
    buffer = BytesIO()
    img.save(buffer, 'JPEG', quality=quality, optimize=True)
    return ContentFile(buffer.getvalue())

# Post model
class Post(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    picture = models.ImageField(upload_to=user_directory_path, verbose_name='Picture', null=False, default='defaults/default.jpg')
   # picture = models.ImageField(upload_to='posts/', blank=True, null=True)
    caption = models.TextField(max_length=1500, verbose_name='Caption', default='Default caption text')
    posted = models.DateTimeField(auto_now_add=True)  # This will automatically set the time when a post is created. one of the two should be deleted
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True) # This will automatically set the time when a post is created. one of the two should be deleted
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name='posts', null=True, blank=True)
    #tags = models.ManyToManyField(Tag, related_name='tags')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    likes = models.IntegerField(default=0)
    link1 = models.URLField(blank=False, null=True)
    link2 = models.URLField(blank=True, null=True)
    tiktok_cover1 = models.ImageField(upload_to=user_directory_path, blank=True, null=True)
    tiktok_cover2 = models.ImageField(upload_to=user_directory_path, blank=True, null=True)

    @property
    def tiktok_cover1_url(self):
        return self.tiktok_cover1.url if self.tiktok_cover1 else ''

    @property
    def tiktok_cover2_url(self):
        return self.tiktok_cover2.url if self.tiktok_cover2 else ''

    def save(self, *args, **kwargs):
        import os
        for field_name in ('tiktok_cover1', 'tiktok_cover2'):
            field_file = getattr(self, field_name)
            if field_file and not field_file._committed:
                base = os.path.splitext(os.path.basename(field_file.name))[0] or 'cover'
                field_file.save(f"{base}.jpg", shrink_cover(field_file.file), save=False)
        super().save(*args, **kwargs)



    def __str__(self):
        return self.caption[:50]  # Returns first 50 characters of the caption


    def get_absolute_url(self):
        return reverse('postdetails', args=[str(self.id)])

# Follow model
class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='follower')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')

# Stream model
class Stream(models.Model):
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stream_following')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    date = models.DateTimeField()

# Signal handler for adding posts to the stream
def add_post(sender, instance, *args, **kwargs):
    post = instance
    user = post.user
    followers = Follow.objects.filter(following=user)
    for follower in followers:
        stream = Stream(
            post=post,
            user=follower.follower,
            date=post.posted,
            following=user
        )
        stream.save()


class Likes(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_like')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='post_likes')
    liked_at = models.DateTimeField(auto_now_add=True, null=True)

# Connect the post_save signal to the add_post function
post_save.connect(add_post, sender=Post)


class SavedItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='saved_posts')
    saved_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} saved {self.post.id}"


class PostView(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post = models.ForeignKey('Post', on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'post')  # Optional: avoid duplicates

    def __str__(self):
        return f"{self.user} viewed {self.post}"


class ApprovedTagAuthor(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='approved_tags')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, related_name='approved_authors')

    class Meta:
        unique_together = ('author', 'tag')  # Ensure one entry per combination

    def __str__(self):
        return f"{self.author.username} + {self.tag.title}"



class SemanticTag(models.Model):
    """AI-generated invisible tags for algorithm and ad matching"""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='semantic_tags')
    entity = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    parent_category = models.CharField(max_length=100, blank=True)
    grandparent_category = models.CharField(max_length=100, blank=True)
    semantic_labels = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.entity} → {self.category} → {self.parent_category}"


class UserInterest(models.Model):
    """Tracks which entities a user has shown interest in through clicks"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interests')
    entity = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    parent_category = models.CharField(max_length=100, blank=True)
    grandparent_category = models.CharField(max_length=100, blank=True)
    semantic_labels = models.TextField(blank=True, default='')
    click_count = models.IntegerField(default=1)
    last_clicked = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'entity')
        ordering = ['-click_count', '-last_clicked']

    def __str__(self):
        return f"{self.user.username} → {self.entity} ({self.click_count} clicks)"


class ApprovedWriterEntity(models.Model):
    """Entities approved by migaja for a specific writer to appear on Frontpage"""
    writer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='approved_entities')
    entity = models.CharField(max_length=100)
    approved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('writer', 'entity')

    def __str__(self):
        return f"{self.writer.username} → {self.entity}"



class BannerAd(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    advertiser = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ads')
    image = models.ImageField(upload_to='ads/')
    description = models.TextField(max_length=300)
    entities = models.TextField(blank=True, default='')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    impressions = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.advertiser.username} — {self.description[:50]} ({self.status})"









