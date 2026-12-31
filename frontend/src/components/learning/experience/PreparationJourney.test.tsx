import {afterEach, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import {PreparationPages} from './PreparationPages';

vi.mock('./StudyHorizonCard', () => ({default: () => <p>Structured pathway</p>}));
afterEach(cleanup);

it('shows a retryable outage instead of claiming there are no released lessons', async () => {
  const retry = vi.fn();
  render(<MemoryRouter><PreparationPages screen={{kind:'journey',skills:[],lessons:[],unavailable:['lessons','evidence']}} execute={vi.fn()} busy={false} onRetry={retry}/></MemoryRouter>);
  expect(await screen.findByText('Structured pathway')).toBeInTheDocument();
  expect(screen.getByRole('alert')).toHaveTextContent('released lesson catalog could not be loaded');
  expect(screen.getByText('Lesson availability is temporarily unknown.')).toBeInTheDocument();
  expect(screen.queryByText('No eligible published activities are available for this selection.')).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole('button',{name:'Retry loading journey'}));
  expect(retry).toHaveBeenCalledOnce();
});
