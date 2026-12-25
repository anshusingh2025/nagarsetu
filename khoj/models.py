
from django.db import models
from django.contrib.auth.models import User



class LostFoundItem(models.Model):

    ITEM_TYPE_CHOICES = [
        ('Lost', 'Lost'),
        ('Found', 'Found'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Claimed', 'Claimed'),
        ('Closed', 'Closed'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='khoj_items'
    )

    item_type = models.CharField(
        max_length=10,
        choices=ITEM_TYPE_CHOICES
    )

    title = models.CharField(max_length=200)

    description = models.TextField()

    category = models.CharField(max_length=100)

    location = models.CharField(max_length=200)

    date_lost_found = models.DateField()

    image = models.ImageField(
        upload_to='khoj/items/',
        blank=True,
        null=True
    )

    contact_mobile = models.CharField(max_length=10)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item_type} - {self.title}"


class ItemClaim(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    item = models.ForeignKey(
        LostFoundItem,
        on_delete=models.CASCADE,
        related_name='claims'
    )

    claimant = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='item_claims'
    )

    message = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.claimant.username} - {self.item.title}"
