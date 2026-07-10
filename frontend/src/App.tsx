import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components';
import {
  Dashboard,
  InspectionsList,
  InspectionNew,
  InspectionDetail,
  Assets,
  Reports,
} from './pages';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/inspections" element={<InspectionsList />} />
          <Route path="/inspections/new" element={<InspectionNew />} />
          <Route path="/inspections/:id" element={<InspectionDetail />} />
          <Route path="/assets" element={<Assets />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
};
