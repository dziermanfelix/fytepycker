from django.conf import settings
from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Prefetch
from .serializers import EventSerializer, EventCardSerializer
from .models import Event, Fight
from django.shortcuts import get_object_or_404
from .scraper import Scraper


class EventView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        event_id = kwargs.get("event_id")
        if not event_id:
            include_past = request.GET.get("include_past") in ("1", "true", "True")
            upcoming_events = Event.objects.exclude(complete=True).order_by('date')
            response_data = {
                'upcoming': EventCardSerializer(upcoming_events, many=True).data,
            }
            if include_past:
                past_events = Event.objects.filter(complete=True).order_by('-date')
                response_data['past'] = EventCardSerializer(past_events, many=True).data
            return Response(response_data)

        event = get_object_or_404(
            Event.objects.prefetch_related(
                Prefetch('fights', queryset=Fight.objects.order_by('order')),
            ),
            id=event_id,
        )
        return Response({'event': EventSerializer(event).data})


class ScraperView(APIView):
    permission_classes = []  # auth checked in get()
    authentication_classes = [SessionAuthentication, BasicAuthentication]

    def get(self, request):
        secret = settings.SCRAPE_SECRET
        token = request.query_params.get('token') or request.headers.get('X-Scrape-Token') or ''
        is_staff = request.user.is_authenticated and request.user.is_staff
        if not (is_staff or (secret and token == secret)):
            return Response(
                {'error': 'You must be a staff user or provide a valid token to access this endpoint'},
                status=status.HTTP_403_FORBIDDEN,
            )
        events, changes = Scraper().scrape()
        return Response({
            'ok': True,
            'events_updated': len(events),
            'events': [
                {
                    'id': event.id,
                    'name': event.name,
                    'headline': event.headline,
                    'date': event.date.isoformat(),
                    'fight_count': event.fights.count(),
                }
                for event in events
            ],
            'changes': changes,
        })
