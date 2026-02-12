import './NavigationBar.css';

const NavigationBar = ({ selectedIndex, onSelect }) => {
  const navItems = [
    { icon: '🏠', label: 'HOME' },
    { icon: '📹', label: 'CAMERA' },
    { icon: '🗺️', label: 'MAP' },
    { icon: '📡', label: 'LIDAR SLAM' },
    { icon: '⚙️', label: 'SETTINGS' }
  ];

  return (
    <nav className="navigation-bar">
      {navItems.map((item, index) => (
        <button
          key={index}
          className={`nav-item ${selectedIndex === index ? 'active' : ''}`}
          onClick={() => onSelect(index)}
        >
          <span className="nav-icon">{item.icon}</span>
          <span className="nav-label">{item.label}</span>
        </button>
      ))}
    </nav>
  );
};

export default NavigationBar;
