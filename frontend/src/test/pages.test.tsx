import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { PageHeader, Card } from '../pages/shared'

vi.mock('../api', () => ({
  get: vi.fn().mockResolvedValue({ items: [], stats: { total_generations: 0, total_history: 0, total_favourites: 0, by_language: {}, by_operation: {} }, user: { username: 'u', role: 'user' } }),
  post: vi.fn().mockResolvedValue({}),
  del: vi.fn().mockResolvedValue({}),
}))

describe('shared UI', () => {
  it('renders card content', () => {
    render(<Card><div>inside</div></Card>)
    expect(screen.getByText('inside')).toBeInTheDocument()
  })
  it('renders page header subtitle', () => {
    render(<MemoryRouter><PageHeader title="T" subtitle="S" /></MemoryRouter>)
    expect(screen.getByText('T')).toBeInTheDocument()
    expect(screen.getByText('S')).toBeInTheDocument()
  })
})
