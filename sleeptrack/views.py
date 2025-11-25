from django.shortcuts import render, redirect
from .models import AudioRecord, UserProfile
from .forms import UserProfileForm
from .analyze import analyze_audio
import librosa
from django.core.files.storage import default_storage
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login as auth_login, authenticate
from django.contrib.auth.models import User
import os
import json
from .forms import DiaryForm
from .models import SleepDiary, Follow, Like
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

def record_page(request):
    return redirect('measure')

@login_required
def top_page(request):
    latest = AudioRecord.objects.order_by('-uploaded_at').first()
    analysis_summary = {'deep': 0, 'light': 0}
    analysis_error = None
    default_score = 88
    sleep_score = default_score
    # default sleep duration (8h20m)
    sleep_hours = 8
    sleep_minutes = 20
    sleep_duration_seconds = None

    if latest:
        try:
            # analysis for deep/light counts
            analysis = analyze_audio(latest.file.path)
            for _, label in analysis:
                if label == 'deep':
                    analysis_summary['deep'] += 1
                else:
                    analysis_summary['light'] += 1
            total = analysis_summary['deep'] + analysis_summary['light']
            if total > 0:
                sleep_score = round((analysis_summary['deep'] / total) * 100)

            # compute duration from audio file using librosa
            try:
                duration = librosa.get_duration(filename=latest.file.path)
                sleep_duration_seconds = int(duration)
                sleep_hours = int(sleep_duration_seconds // 3600)
                sleep_minutes = int((sleep_duration_seconds % 3600) // 60)
            except Exception:
                # keep defaults if librosa fails
                sleep_duration_seconds = None
        except Exception as e:
            analysis_error = str(e)

    # determine whether we actually have usable audio duration
    has_audio = bool(latest and sleep_duration_seconds is not None)

    # if there's no audio, set duration to 0 minutes as requested
    if not has_audio:
        sleep_hours = 0
        sleep_minutes = 0

    # count audio files on disk under MEDIA_ROOT/audio if available
    audio_files_count = 0
    try:
        audio_dir = os.path.join(settings.MEDIA_ROOT, 'audio')
        if os.path.isdir(audio_dir):
            audio_files_count = sum(1 for f in os.listdir(audio_dir) if os.path.isfile(os.path.join(audio_dir, f)))
    except Exception:
        audio_files_count = AudioRecord.objects.count()

    return render(request, 'sleeptrack/dashboard.html', {
        'analysis_summary_json': json.dumps(analysis_summary),
        'sleep_score': sleep_score,
        'analysis_error': analysis_error,
        'sleep_hours': sleep_hours,
        'sleep_minutes': sleep_minutes,
        'sleep_duration_seconds': sleep_duration_seconds,
        'has_audio': has_audio,
        'recording_count': audio_files_count,
    })

def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        context = {'username': username, 'email': email}

        if username and password and email:
            if User.objects.filter(username=username).exists():
                context['error'] = 'そのユーザー名は既に使われています。別のユーザー名を選んでください。'
                return render(request, 'sleeptrack/register.html', context)
            user = User.objects.create_user(username=username, password=password, email=email)
            user.save()
            user = authenticate(request, username=username, password=password)
            if user:
                auth_login(request, user)
                return redirect('top')
    return render(request, 'sleeptrack/register.html')

def measure(request):
    return render(request, 'sleeptrack/measure.html')

def upload_audio(request):
    if request.method == 'POST' and request.FILES.get('audio'):
        audio = request.FILES['audio']
        record = AudioRecord.objects.create(file=audio)
        return redirect('graph', record_id=record.id)
    return redirect('record')

@login_required
def timeline(request):
    # URLのパラメータ ( ?tab=... ) を読み取る
    tab = request.GET.get('tab', 'my')  # デフォルトは 'my'
    current_tab = tab

    # build diary queryset
    if tab == 'everyone':
        # show posts from users the current user follows; if anonymous, show recent posts
        if request.user.is_authenticated:
            following_qs = Follow.objects.filter(follower=request.user).values_list('following_id', flat=True)
            posts = SleepDiary.objects.filter(user_id__in=list(following_qs)).order_by('-created_at')[:50]
        else:
            posts = SleepDiary.objects.order_by('-created_at')[:50]
    else:
        # my diary posts
        if request.user.is_authenticated:
            posts = SleepDiary.objects.filter(user=request.user).order_by('-created_at')[:50]
        else:
            posts = SleepDiary.objects.order_by('-created_at')[:50]

    return render(request, 'sleeptrack/timeline.html', {
        'records': posts,
        'current_tab': current_tab
    })


@login_required
def diary_edit(request, diary_id):
    diary = get_object_or_404(SleepDiary, pk=diary_id)
    if diary.user != request.user:
        return HttpResponseForbidden('許可されていません')
    if request.method == 'POST':
        form = DiaryForm(request.POST, instance=diary)
        if form.is_valid():
            form.save()
            return redirect('timeline')
    else:
        form = DiaryForm(instance=diary)
    return render(request, 'sleeptrack/timeline_update.html', {'form': form, 'editing': True, 'diary': diary})


@login_required
@require_POST
def diary_delete(request, diary_id):
    diary = get_object_or_404(SleepDiary, pk=diary_id)
    if diary.user != request.user:
        return HttpResponseForbidden('許可されていません')
    diary.delete()
    return redirect('timeline')


@login_required
@require_POST
def follow_toggle(request, user_id):
    # follow/unfollow the target user
    target = get_object_or_404(get_user_model(), pk=user_id)
    if target == request.user:
        return JsonResponse({'error': '自分自身はフォローできません。'}, status=400)
    try:
        obj, created = Follow.objects.get_or_create(follower=request.user, following=target)
        if not created:
            # already following -> unfollow
            obj.delete()
            if request.headers.get('Accept') == 'application/json':
                return JsonResponse({'status': 'unfollowed'})
            return redirect(request.META.get('HTTP_REFERER', 'timeline'))
        if request.headers.get('Accept') == 'application/json':
            return JsonResponse({'status': 'followed'})
        return redirect(request.META.get('HTTP_REFERER', 'timeline'))
    except IntegrityError:
        if request.headers.get('Accept') == 'application/json':
            return JsonResponse({'error': 'DBエラー'}, status=500)
        return redirect(request.META.get('HTTP_REFERER', 'timeline'))


@login_required
@require_POST
def like_toggle(request, diary_id):
    diary = get_object_or_404(SleepDiary, pk=diary_id)
    try:
        obj, created = Like.objects.get_or_create(user=request.user, diary=diary)
        if not created:
            # already liked -> remove
            obj.delete()
            liked = False
        else:
            liked = True
    except IntegrityError:
        return JsonResponse({'error': 'DBエラー'}, status=500)
    count = diary.likes.count()
    return JsonResponse({'liked': liked, 'count': count})

@login_required
def ai_advice(request):
    latest = AudioRecord.objects.order_by('-uploaded_at').first()
    context = {
        'analysis': [],
        'deep_count': 0,
        'light_count': 0,
        'deep_pct': 0,
        'light_pct': 0,
        'advice_list': [],
        'error': None,
    }

    if latest:
        try:
            analysis = analyze_audio(latest.file.path)
            context['analysis'] = analysis
            deep_count = sum(1 for _, d in analysis if d == 'deep')
            light_count = sum(1 for _, d in analysis if d == 'light')
            total = deep_count + light_count
            context['deep_count'] = deep_count
            context['light_count'] = light_count
            if total > 0:
                context['deep_pct'] = round(deep_count / total * 100)
                context['light_pct'] = round(light_count / total * 100)

            # simple rule-based advices using if statements
            if total == 0:
                context['advice_list'].append('音声データが不足しています。録音を行ってください。')
            else:
                # if deep sleep is low
                if context['deep_pct'] < 20:
                    context['advice_list'].append('深い睡眠の割合が非常に低いです。就寝前のスマホ利用を減らしましょう。')
                    context['advice_list'].append('就寝ルーティン（照明を落とす、リラックスする）の導入を検討してください。')
                elif context['deep_pct'] < 40:
                    context['advice_list'].append('深い睡眠の割合がやや低めです。カフェイン摂取の時間帯を見直しましょう。')
                else:
                    context['advice_list'].append('深い睡眠の割合は良好です。現在の生活習慣を維持してください。')

                # additional advice when light sleep dominates
                if context['light_pct'] > 70:
                    context['advice_list'].append('浅い睡眠が多いようです。寝室の環境（温度・騒音）を見直してください。')

        except Exception as e:
            context['error'] = str(e)

    return render(request, 'sleeptrack/ai_advice.html', context)

def graph_page(request, record_id):
    record = AudioRecord.objects.get(id=record_id)
    try:
        file_path = record.file.path
    except ValueError:
        return render(request, 'sleeptrack/graph.html', {
            'analysis': [],
            'error': 'アップロードされたファイルが見つかりません。'
        })

    try:
        analysis = analyze_audio(file_path)
    except Exception as e:
        return render(request, 'sleeptrack/graph.html', {
            'analysis_json': '[]',
            'error': str(e)
        })

    analysis_json = json.dumps(analysis)
    return render(request, 'sleeptrack/graph.html', {
        'analysis_json': analysis_json
    })

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from .models import UserProfile
from .forms import UserProfileForm

@login_required
def profile_page(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    error = None

    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        new_username = request.POST.get('username', '').strip()

        if form.is_valid():
            if new_username and new_username != request.user.username:
                if User.objects.filter(username=new_username).exclude(pk=request.user.pk).exists():
                    error = 'そのユーザー名は既に使われています。別のユーザー名を選んでください。'
                else:
                    request.user.username = new_username
                    request.user.save()

            if not error:
                form.save()
                return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)

    return render(request, 'sleeptrack/profile.html', {
        'form': form,
        'profile': profile,
        'error': error
    })

@login_required
def timeline_create(request):
    if request.method == 'POST':
        form = DiaryForm(request.POST)
        if form.is_valid():
            diary = form.save(commit=False)
            diary.user = request.user
            diary.save()
            return redirect('timeline')
    else:
        form = DiaryForm()
    return render(request, 'sleeptrack/timeline_create.html', {'form': form})

from django.views.decorators.http import require_POST

@login_required
def timeline_delete_confirm(request, diary_id):
    diary = get_object_or_404(SleepDiary, pk=diary_id)
    if diary.user != request.user:
        return HttpResponseForbidden('許可されていません')
    return render(request, 'sleeptrack/timeline_delete.html', {'record': diary})

@login_required
@require_POST
def timeline_delete_execute(request, diary_id):
    diary = get_object_or_404(SleepDiary, pk=diary_id)
    if diary.user != request.user:
        return HttpResponseForbidden('許可されていません')
    diary.delete()
    return render(request, 'sleeptrack/timeline_delete_success.html')

# views.py
from django.core.mail import EmailMessage
from django.conf import settings
from django.shortcuts import render

def contact_page(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        message = request.POST.get('message', '').strip()

        subject = 'NERUKA お問い合わせ'
        body = f"送信者: {email}\n\n内容:\n{message}"

        email_message = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=['Shion.s0430@icloud.com'],
        )
        email_message.content_subtype = 'plain'
        email_message.encoding = 'utf-8'
        email_message.send()

        return render(request, 'sleeptrack/contact.html', {'success': True})

    return render(request, 'sleeptrack/contact.html')