import { Descendant, BaseEditor, BaseRange, Range, Element } from 'slate'
import { ReactEditor } from 'slate-react'
import { HistoryEditor } from 'slate-history'

/* ---------------------------------- */
/* Elements */
/* ---------------------------------- */

export type ParagraphElement = {
  type: 'paragraph'
  align?: string
  children: Descendant[]
}

export type HeadingOneElement = {
  type: 'heading-one'
  align?: string
  children: Descendant[]
}

export type HeadingTwoElement = {
  type: 'heading-two'
  align?: string
  children: Descendant[]
}

export type BlockQuoteElement = {
  type: 'block-quote'
  align?: string
  children: Descendant[]
}

export type BulletedListElement = {
  type: 'bulleted-list'
  align?: string
  children: Descendant[]
}

export type NumberedListElement = {
  type: 'numbered-list'
  children: Descendant[]
}

export type ListItemElement = {
  type: 'list-item'
  children: Descendant[]
}

/* ---------------------------------- */
/* Unions */
/* ---------------------------------- */

export type CustomElementWithAlign =
  | ParagraphElement
  | HeadingOneElement
  | HeadingTwoElement
  | BlockQuoteElement
  | BulletedListElement

export type CustomElement =
  | ParagraphElement
  | HeadingOneElement
  | HeadingTwoElement
  | BlockQuoteElement
  | BulletedListElement
  | NumberedListElement
  | ListItemElement

export type CustomElementType = CustomElement['type']

/* ---------------------------------- */
/* Text */
/* ---------------------------------- */

export type CustomText = {
  bold?: boolean
  italic?: boolean
  underline?: boolean
  code?: boolean
  text: string
}

export type CustomTextKey = keyof Omit<CustomText, 'text'>

/* ---------------------------------- */
/* Editor */
/* ---------------------------------- */

export type CustomEditor = BaseEditor &
  ReactEditor &
  HistoryEditor & {
    nodeToDecorations?: Map<Element, Range[]>
  }

/* ---------------------------------- */
/* Slate */
/* ---------------------------------- */

declare module 'slate' {
  interface CustomTypes {
    Editor: CustomEditor
    Element: CustomElement
    Text: CustomText
    Range: BaseRange & {
      [key: string]: unknown
    }
  }
}
