"""
Universal parser for hierarchical smart home device data
Parses House Context.txt and extracts structured information
"""
import re
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class HouseContextParser:
    """Parse hierarchical house context file into structured data"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.rooms = []
        self.devices = []
        self.device_types = set()
        self.home_groups = []
        
    def parse(self) -> Dict:
        """
        Extract structured data from text file
        
        Returns:
            Dict with rooms, devices, device_types, and home_groups
        """
        logger.info(f"Starting to parse {self.file_path}")
        current_room = None
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.rstrip()
                    
                    # Skip empty lines and format description lines
                    if not line.strip() or line.strip().startswith('Home device') or line.strip().startswith('"id"'):
                        continue
                    
                    # Parse location (Home)
                    if line.strip().startswith('location_'):
                        logger.debug(f"Found home location at line {line_num}")
                        continue
                    
                    # Parse home-level groups
                    if line.strip().startswith('group_'):
                        group_match = re.search(r'group_\d+: (\w+)', line)
                        if group_match:
                            self.home_groups.append(group_match.group(1))
                            self.device_types.add(group_match.group(1))
                        continue
                    
                    # Parse room definitions
                    if line.strip().startswith('room_'):
                        room_match = re.search(r'room_(\d+): "([^"]+)"', line)
                        if room_match:
                            current_room = {
                                'id': f'room_{room_match.group(1)}',
                                'name': room_match.group(2),
                                'devices': []
                            }
                            self.rooms.append(current_room)
                            logger.debug(f"Found room: {current_room['name']}")
                        continue
                    
                    # Parse device definitions
                    if line.strip().startswith('device_') and current_room:
                        device_match = re.search(
                            r'device_(\d+): (\w+), "([^"]+)"(?:, "([^"]+)")?', 
                            line
                        )
                        
                        if device_match:
                            device_id = device_match.group(1)
                            device_type = device_match.group(2)
                            device_name = device_match.group(3)
                            device_status = device_match.group(4) if device_match.group(4) else 'unknown'
                            
                            # Skip "all devices" and group aggregations
                            if device_type == 'AllDevices' or device_name.startswith('all '):
                                logger.debug(f"Skipping aggregation device: {device_name}")
                                continue
                            
                            device = {
                                'id': f'device_{device_id}',
                                'type': device_type,
                                'name': device_name,
                                'status': device_status,
                                'room_id': current_room['id'],
                                'room_name': current_room['name']
                            }
                            
                            self.devices.append(device)
                            self.device_types.add(device_type)
                            current_room['devices'].append(device['id'])
                            logger.debug(f"Found device: {device_name} ({device_type})")
            
            logger.info(f"Parsing complete: {len(self.rooms)} rooms, {len(self.devices)} devices")
            
            return {
                'rooms': self.rooms,
                'devices': self.devices,
                'device_types': list(self.device_types),
                'home_groups': self.home_groups
            }
            
        except FileNotFoundError:
            logger.error(f"File not found: {self.file_path}")
            raise
        except Exception as e:
            logger.error(f"Error parsing file: {str(e)}")
            raise
    
    def get_statistics(self) -> Dict:
        """Get parsing statistics"""
        return {
            'total_rooms': len(self.rooms),
            'total_devices': len(self.devices),
            'unique_device_types': len(self.device_types),
            'device_types': sorted(list(self.device_types))
        }


if __name__ == "__main__":
    # Test the parser
    logging.basicConfig(level=logging.DEBUG)
    parser = HouseContextParser("House Context.txt")
    data = parser.parse()
    
    print("\n=== Parsing Statistics ===")
    stats = parser.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    print("\n=== Sample Devices ===")
    for device in data['devices'][:5]:
        print(f"{device['id']}: {device['name']} ({device['type']}) in {device['room_name']}")

