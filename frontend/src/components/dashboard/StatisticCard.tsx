import React from 'react';
import Card from '../common/Card';

interface StatisticCardProps {
  title: string;
  value: string;
  change?: string;
  changeType?: 'increase' | 'decrease' | 'none';
  icon: React.ElementType; // Lucide icon component
}

const StatisticCard: React.FC<StatisticCardProps> = ({ title, value, change, changeType = 'none', icon: Icon }) => {
  const changeColorClass =
    changeType === 'increase' ? 'text-success' :
    changeType === 'decrease' ? 'text-danger' :
    'text-secondary-text';

  return (
    <Card className="flex flex-col justify-between p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-medium text-secondary-text uppercase tracking-wider">{title}</h3>
        <div className="p-2 bg-primary-blue/10 text-primary-blue rounded-full">
          <Icon size={20} />
        </div>
      </div>
      <div className="flex items-baseline mb-2">
        <p className="text-3xl font-bold text-main-text">{value}</p>
        {change && (
          <span className={`ml-3 text-sm font-semibold ${changeColorClass}`}>
            {changeType === 'increase' && '↑'}
            {changeType === 'decrease' && '↓'}
            {change}
          </span>
        )}
      </div>
      {/* Optional trend indicator will be added later for charts */}
    </Card>
  );
};

export default StatisticCard;
