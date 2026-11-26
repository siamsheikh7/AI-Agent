import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import Card from '../common/Card';

const data = [
  { name: 'Jan', predictions: 4000 },
  { name: 'Feb', predictions: 3000 },
  { name: 'Mar', predictions: 5000 },
  { name: 'Apr', predictions: 4500 },
  { name: 'May', predictions: 6000 },
  { name: 'Jun', predictions: 5500 },
];

const CKDPredictionActivityChart: React.FC = () => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-semibold text-main-text mb-4">CKD Prediction Activity</h3>
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={data}
            margin={{
              top: 5,
              right: 30,
              left: 20,
              bottom: 5,
            }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
            <XAxis dataKey="name" stroke="#64748B" />
            <YAxis stroke="#64748B" />
            <Tooltip
              contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#E2E8F0', borderRadius: '8px' }}
              labelStyle={{ color: '#0F172A' }}
              itemStyle={{ color: '#0F172A' }}
            />
            <Line type="monotone" dataKey="predictions" stroke="#2563EB" activeDot={{ r: 8 }} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

export default CKDPredictionActivityChart;
