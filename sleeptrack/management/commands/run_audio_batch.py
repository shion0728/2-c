from django.core.management.base import BaseCommand
from sleeptrack.tasks import run_audio_analysis
import os

class Command(BaseCommand):
    help = 'Send audio analysis tasks to Celery'

    def handle(self, *args, **options):
        audio_dir = '/app/media_audio'

        if not os.path.exists(audio_dir):
            self.stderr.write(self.style.ERROR(f"Directory not found: {audio_dir}"))
            return

        files = [f for f in os.listdir(audio_dir) if f.endswith(('.wav', '.mp3'))]
        self.stdout.write(f"Found {len(files)} audio files.")

        for filename in files:
            file_path = os.path.join(audio_dir, filename)
            run_audio_analysis.delay(file_path)
            self.stdout.write(f"Task sent for: {filename}")