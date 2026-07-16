from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView
)
from django.http import JsonResponse
from django.contrib import messages
import os
import requests
from .models import Post, Comment, Profile

class PostListView(ListView):
    model = Post
    template_name = 'blog/home.html'
    context_object_name = 'posts'
    ordering = ['-created_date']
    paginate_by = 5

class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/post_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comments'] = self.object.comments.all().order_by('-created_date')
        return context

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    template_name = 'blog/post_form.html'
    fields = ['title', 'content']

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        profile, created = Profile.objects.get_or_create(user=request.user)
        if not profile.deepidv_verified:
            messages.warning(request, "You must complete deepidv kyc verification before you can write a post.")
            return redirect('deepidv-verify')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    template_name = 'blog/post_form.html'
    fields = ['title', 'content']

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = '/'

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author

@login_required
def add_comment(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == 'POST':
        content = request.POST.get('content')
        Comment.objects.create(post=post, author=request.user, content=content)
        return redirect('post-detail', pk=pk)
    return redirect('post-detail', pk=pk)

@login_required
def like_post(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
    return JsonResponse({'liked': liked, 'total_likes': post.total_likes()})

@login_required
def deepidv_verify(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        api_key = os.environ.get('deepidv_api_key')
        if not api_key:
            messages.error(request, "deepidv api key is not configured in environment variables.")
            return redirect('deepidv-verify')

        workflow_id = os.environ.get('deepidv_workflow_id')
        api_url = os.environ.get('deepidv_api_url', 'https://api.deepidv.com').rstrip('/')

        headers = {
            'x-api-key': api_key,
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'email': request.user.email,
            'externalId': str(request.user.id)
        }
        if workflow_id:
            payload['workflowId'] = workflow_id

        try:
            response = requests.post(f"{api_url}/v1/sessions", json=payload, headers=headers, timeout=10)
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                session_id = data.get('id')
                verification_url = data.get('url') or data.get('verification_url') or data.get('verificationLink')

                profile.deepidv_session_id = session_id
                profile.deepidv_url = verification_url
                profile.deepidv_status = data.get('status', 'pending').lower()
                profile.save()

                if verification_url:
                    return redirect(verification_url)
                else:
                    messages.success(request, "deepidv kyc verification session created successfully.")
            else:
                error_msg = f"API error ({response.status_code}): {response.text}"
                messages.error(request, f"Failed to start deepidv verification session. {error_msg}")
        except requests.RequestException as e:
            messages.error(request, f"Failed to connect to deepidv API: {str(e)}")

        return redirect('deepidv-verify')

    return render(request, 'blog/deepidv_verify.html', {'profile': profile})

@login_required
def deepidv_check_status(request):
    profile, created = Profile.objects.get_or_create(user=request.user)
    if not profile.deepidv_session_id:
        messages.error(request, "No active deepidv verification session found.")
        return redirect('deepidv-verify')

    api_key = os.environ.get('deepidv_api_key')
    if not api_key:
        messages.error(request, "deepidv api key is not configured in environment variables.")
        return redirect('deepidv-verify')

    api_url = os.environ.get('deepidv_api_url', 'https://api.deepidv.com').rstrip('/')

    headers = {
        'x-api-key': api_key,
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(f"{api_url}/v1/sessions/{profile.deepidv_session_id}", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            status = data.get('status', '').lower()
            profile.deepidv_status = status

            if status == 'verified':
                profile.deepidv_verified = True
                messages.success(request, "Congratulations! Your deepidv kyc verification is complete.")
            elif status == 'rejected':
                profile.deepidv_verified = False
                messages.error(request, "Your deepidv kyc verification was rejected. Please try again.")
            else:
                messages.info(request, f"Your verification is still {status}.")
            profile.save()
        else:
            messages.error(request, f"Failed to fetch session status. API error: {response.text}")
    except requests.RequestException as e:
        messages.error(request, f"Failed to connect to deepidv API: {str(e)}")

    return redirect('deepidv-verify')

