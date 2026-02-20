"""
Map device types to capabilities and define scenarios
Includes synonym dictionaries for fuzzy matching
"""
from typing import List, Dict, Set
import logging

logger = logging.getLogger(__name__)


class CapabilityMapper:
    """Maps device types to capabilities and manages scenarios"""
    
    # Device type to capabilities mapping
    DEVICE_CAPABILITIES = {
        'AirConditioner': ['cooling', 'heating', 'temperature_control', 'comfort', 'climate'],
        'Thermostat': ['temperature_control', 'heating', 'climate', 'comfort'],
        'Light': ['illumination', 'brightness', 'visibility', 'ambiance'],
        'SmartPlug': ['power_control', 'energy_management'],
        'Television': ['entertainment', 'viewing', 'media', 'display'],
        'Switch': ['power_control', 'on_off_control'],
        'MotionSensor': ['presence_detection', 'automation_trigger', 'security', 'monitoring'],
        'LeakSensor': ['water_detection', 'safety', 'alert', 'monitoring'],
        'SmartLock': ['security', 'access_control', 'entry', 'safety'],
        'Camera': ['security', 'monitoring', 'surveillance', 'safety'],
        'SmartMonitor': ['display', 'computing', 'viewing', 'work'],
        'MultiFunctionalSensor': ['sensing', 'monitoring', 'automation_trigger'],
        'WiFiRouter': ['connectivity', 'network', 'internet']
    }
    
    # Device type synonyms for rich embeddings
    DEVICE_TYPE_SYNONYMS = {
        'AirConditioner': ['AC', 'air conditioner', 'cooling device', 'climate control', 'HVAC', 'air cooling', 'cooler', 'air conditioning unit'],
        'Light': ['bulb', 'lamp', 'illumination', 'lighting', 'light fixture', 'brightness', 'light source'],
        'Thermostat': ['heater', 'temperature control', 'heating device', 'climate control', 'heating system'],
        'SmartPlug': ['outlet', 'socket', 'power outlet', 'plug', 'smart outlet', 'power socket', 'wall plug'],
        'Television': ['TV', 'television', 'screen', 'display', 'entertainment system', 'telly'],
        'Switch': ['light switch', 'power switch', 'outlet switch', 'wall switch'],
        'MotionSensor': ['motion detector', 'presence sensor', 'movement sensor', 'occupancy sensor', 'PIR sensor'],
        'LeakSensor': ['water sensor', 'leak detector', 'water detector', 'flood sensor', 'moisture sensor'],
        'SmartLock': ['door lock', 'lock', 'smart door lock', 'electronic lock', 'digital lock'],
        'Camera': ['security camera', 'cam', 'surveillance camera', 'video camera', 'CCTV'],
        'SmartMonitor': ['monitor', 'display', 'screen', 'computer monitor', 'display screen']
    }
    
    # Room aliases for fuzzy matching
    ROOM_ALIASES = {
        'Bed Room': ['bedroom', 'sleeping area', 'master bedroom', 'bed area', 'sleeping room'],
        'Study': ['office', 'workspace', 'den', 'work room', 'study room', 'home office'],
        'Living room': ['lounge', 'sitting room', 'family area', 'main room', 'front room'],
        'Kitchen': ['cooking area', 'food prep area', 'cook room'],
        'Family room': ['family area', 'den', 'entertainment room', 'rec room'],
        'Laundry room': ['laundry', 'washing area', 'utility room', 'wash room'],
        'Entrance': ['entry', 'entryway', 'front door', 'doorway', 'foyer'],
        'Garage': ['car area', 'parking', 'car park'],
        'Evangeline Room': ['evangeline', 'evangelines room'],
        'Trinity Room': ['trinity', 'trinitys room'],
        '1st Floor Hallway': ['first floor hallway', 'hallway', 'corridor', 'first floor corridor'],
    }
    
    # Typical activities by room type
    ROOM_ACTIVITIES = {
        'Bed Room': 'sleeping, resting, relaxation, comfort, nighttime, sleep, rest',
        'Study': 'working, studying, reading, focus, productivity, concentration, work',
        'Kitchen': 'cooking, dining, food preparation, eating, meals',
        'Living room': 'relaxing, entertainment, socializing, watching TV, guests, family time',
        'Family room': 'entertainment, family time, relaxation, togetherness, leisure',
        'Laundry room': 'cleaning, laundry, washing, maintenance, chores',
        'Garage': 'parking, storage, workshop, cars, tools',
        'Entrance': 'entry, exit, welcoming guests, arriving, leaving',
        '1st Floor Hallway': 'passing through, transit, walking, movement',
        'Evangeline Room': 'personal space, private room, bedroom activities',
        'Trinity Room': 'personal space, private room, bedroom activities',
    }
    
    # Action verbs by capability
    ACTION_VERBS = {
        'cooling': ['cool', 'chill', 'lower temperature', 'make cold', 'cool down', 'air condition', 'refresh'],
        'heating': ['heat', 'warm', 'warm up', 'raise temperature', 'make warm', 'heat up'],
        'illumination': ['light up', 'brighten', 'illuminate', 'turn on light', 'make bright', 'shine'],
        'power_control': ['turn on', 'turn off', 'switch on', 'switch off', 'power on', 'power off', 'activate', 'deactivate'],
        'temperature_control': ['set temperature', 'adjust temp', 'control temperature', 'change temp', 'regulate temperature'],
        'security': ['secure', 'lock', 'monitor', 'watch', 'surveil', 'protect', 'guard'],
        'presence_detection': ['detect', 'sense', 'check presence', 'see if anyone', 'detect motion', 'check occupancy'],
        'entertainment': ['watch', 'view', 'play', 'enjoy', 'entertain'],
        'monitoring': ['monitor', 'check', 'watch', 'observe', 'track'],
    }
    
    # Capability descriptions with user intents
    CAPABILITY_DESCRIPTIONS = {
        'cooling': 'cooling, cold, air conditioning, chill, refresh, lower temperature, feeling hot, too warm, sweating, need AC',
        'heating': 'heating, warm, heat up, raise temperature, comfort warmth, feeling cold, chilly, need warmth',
        'illumination': 'light, brightness, visibility, lighting, illuminate, see, too dark, need light, cant see',
        'temperature_control': 'temperature, climate, thermal comfort, regulate heat, adjust temperature',
        'comfort': 'comfortable, cozy, pleasant environment, relaxing atmosphere, feel good',
        'security': 'safe, secure, protection, monitoring, surveillance, safety, guard, protect house',
        'entertainment': 'fun, watching, viewing, enjoyment, leisure, media, movie, show',
        'power_control': 'power, electricity, on off, energy, switch, control device',
        'presence_detection': 'detect people, motion, anyone here, occupancy, movement, check if someone present',
        'water_detection': 'water leak, flood, moisture, water damage, leak detection',
        'monitoring': 'watch, observe, check status, surveillance, keep eye on',
        'climate': 'climate control, air quality, temperature, humidity, comfort',
    }
    
    # Scenarios for ambiguous commands
    SCENARIOS = [
        {
            'name': 'sleep_comfort',
            'keywords': ['sleep', 'bedtime', 'rest', 'night', 'sleepy', 'tired', 'going to bed', 'prepare for sleep'],
            'description': 'sleep comfort bedtime going to bed rest night time sleepy tired prepare for sleep comfortable sleeping ready for bed',
            'room_types': ['Bed Room'],
            'actions': [
                {'device_type': 'Light', 'action': 'turn_off', 'priority': 1, 'reasoning': 'darkness promotes sleep'},
                {'device_type': 'AirConditioner', 'action': 'cool_19', 'priority': 2, 'reasoning': 'optimal sleep temperature 19°C'},
                {'device_type': 'Thermostat', 'action': 'turn_off', 'priority': 3, 'reasoning': 'prevent overheating during sleep'},
                {'device_type': 'Television', 'action': 'turn_off', 'priority': 1, 'reasoning': 'eliminate distractions for sleep'}
            ]
        },
        {
            'name': 'movie_night',
            'keywords': ['movie', 'watch', 'film', 'entertainment', 'cinema', 'viewing', 'watch TV'],
            'description': 'movie night watch film entertainment cinema mode viewing theater experience watch TV shows',
            'room_types': ['Family room', 'Living room'],
            'actions': [
                {'device_type': 'Television', 'action': 'turn_on', 'priority': 1, 'reasoning': 'primary entertainment device'},
                {'device_type': 'Light', 'action': 'dim_30', 'priority': 2, 'reasoning': 'ambiance for viewing'},
                {'device_type': 'AirConditioner', 'action': 'cool_21', 'priority': 3, 'reasoning': 'comfortable viewing temperature'},
                {'device_type': 'SmartPlug', 'action': 'turn_on', 'priority': 2, 'reasoning': 'power ambient devices'}
            ]
        },
        {
            'name': 'energy_saving',
            'keywords': ['save energy', 'eco', 'power down', 'away', 'leaving', 'energy efficient', 'save power'],
            'description': 'save energy eco mode power down away leaving house energy efficient save power conservation',
            'room_types': ['all'],
            'actions': [
                {'device_type': 'Light', 'action': 'turn_off', 'priority': 1, 'reasoning': 'reduce energy consumption'},
                {'device_type': 'Television', 'action': 'turn_off', 'priority': 1, 'reasoning': 'reduce energy consumption'},
                {'device_type': 'SmartPlug', 'action': 'turn_off', 'priority': 2, 'reasoning': 'eliminate phantom load'},
                {'device_type': 'AirConditioner', 'action': 'turn_off', 'priority': 2, 'reasoning': 'major energy consumer'}
            ]
        },
        {
            'name': 'work_mode',
            'keywords': ['work', 'focus', 'study', 'productivity', 'concentration', 'working'],
            'description': 'work mode focus study productivity concentration working study time need to work',
            'room_types': ['Study', 'office'],
            'actions': [
                {'device_type': 'Light', 'action': 'turn_on_bright', 'priority': 1, 'reasoning': 'good visibility for work'},
                {'device_type': 'SmartMonitor', 'action': 'turn_on', 'priority': 1, 'reasoning': 'work display needed'},
                {'device_type': 'AirConditioner', 'action': 'cool_22', 'priority': 2, 'reasoning': 'alertness temperature'}
            ]
        },
        {
            'name': 'feeling_hot',
            'keywords': ['hot', 'warm', 'heat', 'sweating', 'too warm', 'feeling hot'],
            'description': 'feeling hot warm heat sweating too warm need cooling uncomfortable hot',
            'room_types': ['all'],
            'actions': [
                {'device_type': 'AirConditioner', 'action': 'cool_18', 'priority': 1, 'reasoning': 'immediate cooling needed'},
                {'device_type': 'Thermostat', 'action': 'turn_off', 'priority': 2, 'reasoning': 'stop heating'}
            ]
        },
        {
            'name': 'feeling_cold',
            'keywords': ['cold', 'chilly', 'freezing', 'too cold', 'feeling cold'],
            'description': 'feeling cold chilly freezing too cold need heating uncomfortable cold',
            'room_types': ['all'],
            'actions': [
                {'device_type': 'Thermostat', 'action': 'heat_23', 'priority': 1, 'reasoning': 'warming up needed'},
                {'device_type': 'AirConditioner', 'action': 'turn_off', 'priority': 2, 'reasoning': 'stop cooling'}
            ]
        },
        {
            'name': 'security_mode',
            'keywords': ['secure', 'security', 'lock', 'protect', 'safe', 'guard'],
            'description': 'secure house security mode lock protect safe guard home protection surveillance',
            'room_types': ['all'],
            'actions': [
                {'device_type': 'SmartLock', 'action': 'lock', 'priority': 1, 'reasoning': 'secure entry points'},
                {'device_type': 'Camera', 'action': 'turn_on', 'priority': 1, 'reasoning': 'active monitoring'},
                {'device_type': 'MotionSensor', 'action': 'activate', 'priority': 2, 'reasoning': 'detect intrusions'}
            ]
        }
    ]
    
    @classmethod
    def get_capabilities_for_device(cls, device_type: str) -> List[str]:
        """Get capabilities for a device type"""
        return cls.DEVICE_CAPABILITIES.get(device_type, ['generic_control'])
    
    @classmethod
    def get_type_synonyms(cls, device_type: str) -> List[str]:
        """Get synonyms for a device type"""
        return cls.DEVICE_TYPE_SYNONYMS.get(device_type, [device_type])
    
    @classmethod
    def get_room_aliases(cls, room_name: str) -> List[str]:
        """Get aliases for a room name"""
        return cls.ROOM_ALIASES.get(room_name, [room_name])
    
    @classmethod
    def get_room_activities(cls, room_name: str) -> str:
        """Get typical activities for a room"""
        return cls.ROOM_ACTIVITIES.get(room_name, 'general activities')
    
    @classmethod
    def get_action_verbs(cls, capabilities: List[str]) -> List[str]:
        """Get action verbs for given capabilities"""
        verbs = []
        for cap in capabilities:
            verbs.extend(cls.ACTION_VERBS.get(cap, []))
        return list(set(verbs))  # Remove duplicates
    
    @classmethod
    def get_capability_description(cls, capability: str) -> str:
        """Get rich description for a capability"""
        return cls.CAPABILITY_DESCRIPTIONS.get(capability, capability)
    
    @classmethod
    def get_all_scenarios(cls) -> List[Dict]:
        """Get all scenario definitions"""
        return cls.SCENARIOS
    
    @classmethod
    def get_all_unique_capabilities(cls) -> Set[str]:
        """Get all unique capabilities across all device types"""
        capabilities = set()
        for caps in cls.DEVICE_CAPABILITIES.values():
            capabilities.update(caps)
        return capabilities


if __name__ == "__main__":
    # Test the mapper
    print("=== Device Capabilities ===")
    print(f"AirConditioner: {CapabilityMapper.get_capabilities_for_device('AirConditioner')}")
    print(f"Light: {CapabilityMapper.get_capabilities_for_device('Light')}")
    
    print("\n=== Device Synonyms ===")
    print(f"AirConditioner: {CapabilityMapper.get_type_synonyms('AirConditioner')}")
    
    print("\n=== Room Aliases ===")
    print(f"Bed Room: {CapabilityMapper.get_room_aliases('Bed Room')}")
    
    print("\n=== All Capabilities ===")
    print(f"Total unique capabilities: {len(CapabilityMapper.get_all_unique_capabilities())}")
    print(sorted(CapabilityMapper.get_all_unique_capabilities()))

