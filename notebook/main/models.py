from django.db import models

class Note(models.Model):
  title = models.CharField(max_length=200, blank=True, null=False)
  text = models.TextField(null=False, blank=True)
  created_at = models.DateTimeField(auto_now_add=True)

  def __str__(self):
    return self.title # Return the title or first 50 characters of the note