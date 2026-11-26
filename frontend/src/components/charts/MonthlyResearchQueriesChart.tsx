import React from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import Card from '../common/Card';

const data = [
  { name: 'Jan', queries: 120 },
  { name: 'Feb', queries: 150 },
  { name: 'Mar', queries: 90 },
  { name: 'Apr', queries: 180 },
  { name: 'May', queries: 200 },
  { name: 'Jun', queries: 130 },
];

const MonthlyResearchQueriesChart: React.FC = () => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-semibold text-main-text mb-4">Monthly Research Queries</h3>
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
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
            <Bar dataKey="queries" fill="#38BDF8" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

export default MonthlyResearchQueriesChart;
