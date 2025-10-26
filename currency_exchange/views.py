import os
import random
from datetime import datetime
import requests
from PIL import Image, ImageDraw
from django.http import FileResponse
from django.conf import settings
from decouple import config
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Country
from .serializers import CountrySerializer

class CountryViewSet(viewsets.ModelViewSet):
    queryset = Country.objects.all()
    serializer_class = CountrySerializer
    lookup_field = 'name'

    def get_queryset(self):
        queryset = self.queryset
        region = self.request.query_params.get('region')
        currency = self.request.query_params.get('currency')
        sort = self.request.query_params.get('sort')

        if region:
            queryset = queryset.filter(region__iexact=region)
        if currency:
            queryset = queryset.filter(currency_code__iexact=currency)
        if sort == 'gdp_desc':
            queryset = queryset.order_by('-estimated_gdp')

        return queryset
    
    def retrieve(self, request, *args, **kwargs):
        try:
            return super().retrieve(request, *args, **kwargs)
        except Exception as e:
            # Super().retrieve raises Http404 when not found; return JSON 404
            from django.http import Http404
            if isinstance(e, Http404):
                return Response({"error": "Country not found"}, status=status.HTTP_404_NOT_FOUND)
            raise

    @action(detail=False, methods=['post'])
    def refresh(self, request):
        try:
            # Fetch countries data
            countries_response = requests.get(
                'https://restcountries.com/v2/all?fields=name,capital,region,population,flag,currencies',
                timeout=10
            )
            countries_response.raise_for_status()
            countries_data = countries_response.json()

            # Fetch exchange rates
            exchange_response = requests.get('https://open.er-api.com/v6/latest/USD', timeout=10)
            exchange_response.raise_for_status()
            exchange_data = exchange_response.json()
            rates = exchange_data.get('rates', {})

            for country_data in countries_data:
                name = country_data['name']
                currencies = country_data.get('currencies', [])
                
                # Handle currency according to requirements
                if currencies and len(currencies) > 0:
                    currency_code = currencies[0].get('code')
                    exchange_rate = rates.get(currency_code) if currency_code else None
                else:
                    currency_code = None
                    exchange_rate = None

                population = country_data.get('population', 0)
                multiplier = random.uniform(1000, 2000)
                
                if exchange_rate and exchange_rate > 0:
                    try:
                        estimated_gdp = population * multiplier / float(exchange_rate)
                    except Exception:
                        estimated_gdp = None
                else:
                    # If country has no currencies, estimated_gdp -> 0 per requirements
                    estimated_gdp = 0 if currency_code is None else None

                country_dict = {
                    'name': name,
                    'capital': country_data.get('capital'),
                    'region': country_data.get('region'),
                    'population': population,
                    'currency_code': currency_code,
                    'exchange_rate': exchange_rate,
                    'estimated_gdp': estimated_gdp,
                    'flag_url': country_data.get('flag')
                }

                Country.objects.update_or_create(
                    name=name,
                    defaults=country_dict
                )

            # Generate summary image
            self._generate_summary_image()

            return Response({'message': 'Countries data refreshed successfully'})

        except requests.RequestException as e:
            return Response(
                {
                    'error': 'External data source unavailable', 
                    'details': f'Could not fetch data from external API: {str(e)}'
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        except Exception as e:
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False)
    def status(self, request):
        total_countries = Country.objects.count()
        last_refresh = Country.objects.order_by('-last_refreshed_at').first()
        last_refreshed_at = last_refresh.last_refreshed_at if last_refresh else None

        return Response({
            'total_countries': total_countries,
            'last_refreshed_at': last_refreshed_at
        })

    @action(detail=False)
    def image(self, request):
        cache_dir = config('CACHE_IMAGE_PATH', default='./media/cache/summary.png')
        image_path = os.path.dirname(cache_dir)
        full_path = os.path.join(image_path, 'summary.png')
        if os.path.exists(full_path):
            return FileResponse(open(full_path, 'rb'))
        return Response({'error': 'Summary image not found'}, status=404)

    def _generate_summary_image(self):
        # Create cache directory if it doesn't exist
        cache_path = config('CACHE_IMAGE_PATH', default='./media/cache/summary.png')
        cache_dir = os.path.dirname(cache_path)
        os.makedirs(cache_dir, exist_ok=True)

        # Create image
        img = Image.new('RGB', (800, 600), color='white')
        draw = ImageDraw.Draw(img)

        # Add content
        total_countries = Country.objects.count()
        top_countries = Country.objects.filter(
            estimated_gdp__isnull=False
        ).order_by('-estimated_gdp')[:5]
        
        y_position = 50
        draw.text((50, y_position), f"Total Countries: {total_countries}", fill='black')
        
        y_position += 50
        draw.text((50, y_position), "Top 5 Countries by GDP:", fill='black')
        
        y_position += 30
        for country in top_countries:
            y_position += 30
            # estimated_gdp may be None; show N/A in that case
            gdp_val = country.estimated_gdp if country.estimated_gdp is not None else 0
            try:
                gdp_text = f"{country.name}: ${float(gdp_val):,.2f}"
            except Exception:
                gdp_text = f"{country.name}: N/A"
            draw.text((70, y_position), gdp_text, fill='black')

        y_position += 50
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        draw.text((50, y_position), f"Last Updated: {timestamp}", fill='black')

        # Save image
        img.save(os.path.join(cache_dir, 'summary.png'))

    def destroy(self, request, *args, **kwargs):
        try:
            country = self.get_object()
            country.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Country.DoesNotExist:
            return Response({"error": "Country not found"}, status=status.HTTP_404_NOT_FOUND)
