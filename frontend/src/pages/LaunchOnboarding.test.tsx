import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, waitFor} from '@testing-library/react';
import {MemoryRouter, Route, Routes} from 'react-router-dom';
import {PreviewOnboarding} from './LaunchDashboard';

const request = vi.hoisted(() => vi.fn());
const session = vi.hoisted(() => ({assertCurrent: vi.fn(), confirm: vi.fn()}));
vi.mock('../services/api/request', () => ({requestWithRetry: request}));
vi.mock('../store/authStore', () => ({captureOnboardingSession: () => session}));
vi.mock('./DashboardOverview', () => ({default: () => null}));

afterEach(() => { cleanup(); request.mockReset(); session.assertCurrent.mockReset(); session.confirm.mockReset(); });

const goals = [
  ['Build foundations', 'foundations'],
  ['Prepare for internships', 'internships'],
  ['Prepare for placements', 'placements'],
] as const;
const languages = [['C', 'c'], ['C++', 'cpp'], ['PYTHON', 'python'], ['JAVA', 'java']] as const;

describe('onboarding journey preferences', () => {
  it.each(goals.flatMap(goal => languages.map(language => [goal, language] as const)))(
    'saves %s with %s before opening the dashboard', async ([goalLabel, goal], [languageLabel, language]) => {
      request.mockResolvedValueOnce({revision: 4, targets: []}).mockResolvedValueOnce({}).mockResolvedValueOnce({});
      render(<MemoryRouter initialEntries={['/onboarding']}><Routes><Route path="/onboarding" element={<PreviewOnboarding/>}/><Route path="/dashboard" element={<p>Dashboard opened</p>}/></Routes></MemoryRouter>);
      fireEvent.click(screen.getByRole('button', {name: new RegExp(goalLabel)}));
      fireEvent.click(screen.getByRole('button', {name: 'Year 2'}));
      fireEvent.click(screen.getByRole('button', {name: /Continue/}));
      fireEvent.click(screen.getByRole('button', {name: languageLabel, exact: true}));
      fireEvent.click(screen.getByRole('button', {name: /Continue/}));
      fireEvent.click(screen.getByRole('button', {name: /Continue/}));
      fireEvent.click(screen.getByRole('button', {name: /Open my workspace/}));
      await waitFor(() => expect(screen.getByText('Dashboard opened')).toBeInTheDocument());
      expect(request).toHaveBeenCalledTimes(3);
      expect(request.mock.calls[1][0]).toBe('/api/v1/study/preferences');
      expect(JSON.parse(request.mock.calls[1][1].body)).toMatchObject({revision: 4, preparation_goal: goal, language, academic_year: 2, weekday_minutes: [90,90,90,90,90,0,0]});
      expect(request.mock.calls[2][0]).toBe('/api/v1/auth/onboarding-complete');
      expect(session.confirm).toHaveBeenCalledOnce();
    }
  );
  it('keeps the student on onboarding and shows a save failure', async () => {
    request.mockRejectedValueOnce(new Error('Service unavailable'));
    render(<MemoryRouter><PreviewOnboarding/></MemoryRouter>);
    fireEvent.click(screen.getByRole('button', {name: 'Year 1'}));
    for (let i=0;i<3;i++) fireEvent.click(screen.getByRole('button', {name: /Continue/}));
    fireEvent.click(screen.getByRole('button', {name: /Open my workspace/}));
    expect(await screen.findByRole('alert')).toHaveTextContent('Service unavailable');
    expect(screen.getByRole('button', {name: /Open my workspace/})).toBeEnabled();
  });
  it('stops before writing preferences when the signed-in session changes', async () => {
    request.mockResolvedValueOnce({revision: 1, targets: []});
    session.assertCurrent.mockImplementationOnce(() => { throw new Error('Session changed'); });
    render(<MemoryRouter><PreviewOnboarding/></MemoryRouter>);
    fireEvent.click(screen.getByRole('button', {name: 'Year 1'}));
    for (let i=0;i<3;i++) fireEvent.click(screen.getByRole('button', {name: /Continue/}));
    fireEvent.click(screen.getByRole('button', {name: /Open my workspace/}));
    expect(await screen.findByRole('alert')).toHaveTextContent('Session changed');
    expect(request).toHaveBeenCalledTimes(1);
    expect(session.confirm).not.toHaveBeenCalled();
  });
});
