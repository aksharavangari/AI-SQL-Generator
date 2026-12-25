import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { PageHeader } from '../pages/shared'

describe('smoke', () => {
  it('renders page header', () => {
    render(<MemoryRouter><PageHeader title="Dashboard" subtitle="Hello" /></MemoryRouter>)
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Hello')).toBeInTheDocument()
  })
})
