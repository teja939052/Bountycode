import {afterEach, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import {WorkspaceShell} from './WorkspaceShell';
afterEach(cleanup);
it('exposes home, assessment and revision destinations', () => {
 const navigate = vi.fn();
 render(<MemoryRouter><WorkspaceShell area="assessments" onNavigate={navigate}>Content</WorkspaceShell></MemoryRouter>);
 const main = within(screen.getByRole('navigation', {name:'Main workspace'}));
 expect(main.getByRole('link', {name:'Home'})).toHaveAttribute('href', '/dashboard');
 expect(main.getByRole('link', {name:'Revision'})).toHaveAttribute('href', '/prepare?area=practice&mode=revision');
 expect(main.getByRole('button', {name:'Assessments'})).toHaveAttribute('aria-current', 'page');
 fireEvent.click(main.getByRole('button', {name:'Assessments'}));
 expect(navigate).toHaveBeenCalledWith('assessments');
 expect(within(screen.getByRole('navigation', {name:'Mobile workspace'})).getByRole('button', {name:'Assessments'})).toHaveAttribute('aria-current', 'page');
 expect(screen.getByRole('link', {name:'Revision library'})).toHaveAttribute('href', '/prepare?area=practice&mode=revision');
});
