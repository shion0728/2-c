from celery import shared_task

@shared_task
def run_audio_analysis(file_path):
    # 解析処理
    return "OK"