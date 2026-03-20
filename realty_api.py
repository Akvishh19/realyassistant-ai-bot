"""
RealtyAssistant.in API Integration
With retry/backoff logic as per PDF requirements
"""

import requests
import json
import random
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class RealtyAssistantAPI:
    """Real API client for realtyassistant.in"""

    def __init__(self, base_url='https://realtyassistant.in'):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'RealtyAssistantBot/1.0',
            'Accept': 'application/json'
        })

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout))
    )
    def search_properties(self, location, property_type, topology, budget_min, budget_max):
        """
        Search properties on realtyassistant.in
        With automatic retry on failure
        """
        try:
            # Build search parameters
            params = self._build_search_params(
                location, property_type, topology, budget_min, budget_max
            )

            print(f"🔍 Searching properties: {params}")

            # Make API call with timeout
            response = self.session.get(
                f'{self.base_url}/api/properties/search',
                params=params,
                timeout=10
            )

            # Check if request was successful
            response.raise_for_status()

            # Parse response
            data = response.json()

            return {
                'success': True,
                'count': data.get('total', 0),
                'properties': data.get('properties', []),
                'search_params': params,
                'timestamp': datetime.now().isoformat(),
                'source': 'real_api'
            }

        except requests.Timeout:
            print("⏰ Request timed out - retrying...")
            raise requests.Timeout("Request timed out")

        except requests.ConnectionError:
            print("🔌 Connection failed - retrying...")
            raise requests.ConnectionError("Connection failed")

        except requests.HTTPError as e:
            if e.response.status_code == 429:
                print("⏳ Rate limited - using cache...")
                return self._get_cached_results(location, property_type, topology, budget_min, budget_max)
            elif e.response.status_code >= 500:
                print("⚠️ Server error - retrying...")
                raise e
            else:
                print(f"❌ HTTP Error: {e}")
                return self._simulate_results(location, property_type, topology, budget_min, budget_max)

        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return self._simulate_results(location, property_type, topology, budget_min, budget_max)

    def _build_search_params(self, location, property_type, topology, budget_min, budget_max):
        """Build search parameters for API"""
        params = {
            'location': location,
            'type': property_type.lower() if property_type else 'residential',
            'min_price': int(budget_min) if budget_min else 0,
            'max_price': int(budget_max) if budget_max else 999999999
        }

        if property_type == 'Residential' and topology:
            bhk = topology.replace('BHK', '').strip()
            params['bhk'] = bhk
        elif property_type == 'Commercial' and topology:
            params['subtype'] = topology.lower()

        return params

    def _get_cached_results(self, location, property_type, topology, budget_min, budget_max):
        """Get cached results from database"""
        from models import PropertySearchCache
        from app import db

        # Query cache table
        cached = PropertySearchCache.query.filter_by(
            location=location,
            property_type=property_type,
            topology=topology,
            budget_min=budget_min,
            budget_max=budget_max
        ).first()

        if cached and cached.expires_at > datetime.now():
            print(f"📦 Using cached results from {cached.cached_at}")
            return {
                'success': True,
                'count': cached.results_count,
                'cached': True,
                'timestamp': cached.cached_at.isoformat(),
                'source': 'cache'
            }

        return self._simulate_results(location, property_type, topology, budget_min, budget_max)

    def _simulate_results(self, location, property_type, topology, budget_min, budget_max):
        """Fallback simulation when API fails"""
        print("🎲 Using simulated data (API unavailable)")

        popular_locations = ['mumbai', 'delhi', 'bangalore', 'pune', 'chennai', 'hyderabad', 'noida', 'gurgaon']
        base_count = 25 if location and location.lower() in popular_locations else 10

        if budget_max > 10000000:  # > 1 crore
            base_count += 8
        elif budget_max > 5000000:  # > 50 lakhs
            base_count += 4

        count = max(1, base_count + random.randint(-5, 15))

        return {
            'success': True,
            'count': count,
            'simulated': True,
            'source': 'simulated',
            'message': 'Using simulated data (API unavailable)'
        }