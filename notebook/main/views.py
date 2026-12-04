from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST, require_http_methods
from .models import Note
from .forms import NoteForm

@login_required
def notes(request):
    notes = Note.objects.all()
    return render(request, 'notes.html', {'notes': notes})

@login_required
def note_create(request):
    if request.method == 'POST':
        form = NoteForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('notes')
    else:
        form = NoteForm()
    notes = Note.objects.all().order_by('-created_at')
    return render(request, 'notes.html', {'form': form, 'notes': notes, 'show_create_form': True})

@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            form.save()
            print(f"Note updated: {note}")  # Debugging line
    else:
        form = NoteForm(instance=note)
    notes = Note.objects.all().order_by('-created_at')
    return render(request, 'notes.html', {
        'form': form, 
        'note': note, 
        'notes': notes, 
        'show_edit_form': True,
        'editing_note': note
    })

@login_required
# @require_POST
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    print(f"Deleting note: {note}")  # Debugging line
    note.delete()
    return redirect('notes')