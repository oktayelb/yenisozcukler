from django.core.management.base import BaseCommand, CommandError

from logs.models import ActivityLog


class Command(BaseCommand):
    help = 'Belirtilen günden eski aktivite loglarını siler.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            required=True,
            help='Kaç günden eski kayıtlar silinsin (0 = tümü).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Silme, sadece kaç kayıt silineceğini yaz.',
        )

    def handle(self, *args, **options):
        days = options['days']
        if days < 0:
            raise CommandError('--days negatif olamaz.')

        old_logs = ActivityLog.older_than(days)
        if options['dry_run']:
            message = f'{days} günden eski {old_logs.count()} kayıt silinecekti.'
        else:
            deleted, _ = old_logs.delete()
            message = f'{days} günden eski {deleted} kayıt silindi.'

        if options['verbosity'] > 0:
            self.stdout.write(message)
