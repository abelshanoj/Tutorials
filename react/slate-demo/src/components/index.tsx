import React, { forwardRef } from 'react'
import type { PropsWithChildren, ReactNode, Ref } from 'react'
import ReactDOM from 'react-dom'

/* ---------------------------------- */
/* Base Types */
/* ---------------------------------- */

interface BaseProps {
  className?: string
}

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  active?: boolean
  reversed?: boolean
}

/* ---------------------------------- */
/* Button */
/* ---------------------------------- */

export const Button = forwardRef<
  HTMLButtonElement,
  ButtonProps
>(({ className = '', ...props }, ref) => (
  <button
    {...props}
    ref={ref}
    className={`
      border-none
      bg-transparent
      p-0
      cursor-pointer
      outline-none
      ${className}
    `}
  />
))

/* ---------------------------------- */
/* Icon */
/* ---------------------------------- */

export const Icon = forwardRef(
  (
    { className = '', ...props }: PropsWithChildren<BaseProps>,
    ref: Ref<HTMLSpanElement>
  ) => (
    <span
      {...props}
      ref={ref}
      className={`
        material-icons
        text-[18px]
        align-text-bottom
        ${className}
      `}
    />
  )
)

/* ---------------------------------- */
/* Instruction */
/* ---------------------------------- */

export const Instruction = forwardRef(
  (
    { className = '', ...props }: PropsWithChildren<BaseProps>,
    ref: Ref<HTMLDivElement>
  ) => (
    <div
      {...props}
      ref={ref}
      className={`
        whitespace-pre-wrap
        -mx-5
        mb-2
        px-5
        py-2
        text-sm
        bg-[#f8f8e8]
        ${className}
      `}
    />
  )
)

/* ---------------------------------- */
/* Menu */
/* ---------------------------------- */

export const Menu = forwardRef(
  (
    { className = '', ...props }: PropsWithChildren<BaseProps>,
    ref: Ref<HTMLDivElement>
  ) => (
    <div
      {...props}
      data-test-id="menu"
      ref={ref}
      className={`
        flex
        items-center
        gap-4
        ${className}
      `}
    />
  )
)

/* ---------------------------------- */
/* Portal */
/* ---------------------------------- */

export const Portal = ({ children }: { children?: ReactNode }) => {
  return typeof document === 'object'
    ? ReactDOM.createPortal(children, document.body)
    : null
}

/* ---------------------------------- */
/* Toolbar */
/* ---------------------------------- */

export const Toolbar = forwardRef(
  (
    { className = '', ...props }: PropsWithChildren<BaseProps>,
    ref: Ref<HTMLDivElement>
  ) => (
    <Menu
      {...props}
      ref={ref}
      className={`
        relative
        px-4
        py-2
        -mx-5
        border-b
        border-gray-300
        mb-5
        ${className}
      `}
    />
  )
)
