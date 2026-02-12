import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';
import './MapScreen.css';

// Fix for default marker icon
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconUrl: markerIcon,
  iconRetinaUrl: markerIcon2x,
  shadowUrl: markerShadow,
});

const MapScreen = () => {
  // Robot location (Pune, India - matching Flutter app coordinates)
  const robotLocation = [18.6069264, 73.8725116];

  return (
    <div className="map-screen">
      <MapContainer 
        center={robotLocation} 
        zoom={18} 
        style={{ height: '100%', width: '100%' }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Marker position={robotLocation}>
          <Popup>
            Hexapod Robot Location
          </Popup>
        </Marker>
      </MapContainer>
    </div>
  );
};

export default MapScreen;
