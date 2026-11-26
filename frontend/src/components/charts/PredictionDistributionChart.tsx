import React from 'react';
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts';
import Card from '../common/Card';

const data = [
  { name: 'Stage 1', value: 300, color: '#2563EB' },
  { name: 'Stage 2', value: 500, color: '#38BDF8' },
  { name: 'Stage 3', value: 400, color: '#F59E0B' },
  { name: 'Stage 4', value: 200, color: '#DC2626' },
  { name: 'Stage 5', value: 100, color: '#101D36' },
];

const PredictionDistributionChart: React.FC = () => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-semibold text-main-text mb-4">Prediction Distribution</h3>
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={80}
              fill="#8884d8"
              paddingAngle={5}
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#E2E8F0', borderRadius: '8px' }}
              labelStyle={{ color: '#0F172A' }}
              itemStyle={{ color: '#0F172A' }}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

export default PredictionDistributionChart;
