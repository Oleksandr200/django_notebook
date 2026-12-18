from django.db import models


class Note(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    title = models.CharField(max_length=200, blank=True, null=False)
    text = models.TextField(null=False, blank=False)
    category = models.ForeignKey(
        "Category", on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title  # Return the title or first 50 characters of the note


class Category(models.Model):
    user = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name
