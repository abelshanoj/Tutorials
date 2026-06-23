import isHotkey from 'is-hotkey'
import './index.css'
import React, { KeyboardEvent, useCallback, useMemo } from 'react'
import {
  Descendant,
  Editor,
  Element as SlateElement,
  Transforms,
  createEditor,
} from 'slate'
import { withHistory } from 'slate-history'
import {
  Editable,
  RenderElementProps,
  RenderLeafProps,
  Slate,
  useSlate,
  withReact,
} from 'slate-react'

import {
  Bold,
  Italic,
  Underline,
  Code,
  Quote,
  List,
  ListOrdered,
  AlignLeft,
  AlignCenter,
  AlignRight,
  AlignJustify,
} from 'lucide-react'

import { Button, Toolbar } from './components'
import {
  CustomEditor,
  CustomElement,
  CustomElementType,
  CustomElementWithAlign,
  CustomTextKey,
} from './custom-types'

/* ---------------------------------- */
/* Constants */
/* ---------------------------------- */

const HOTKEYS: Record<string, CustomTextKey> = {
  'mod+b': 'bold',
  'mod+i': 'italic',
  'mod+u': 'underline',
  'mod+`': 'code',
}

const LIST_TYPES = ['numbered-list', 'bulleted-list'] as const
const TEXT_ALIGN_TYPES = ['left', 'center', 'right', 'justify'] as const

type AlignType = (typeof TEXT_ALIGN_TYPES)[number]
type ListType = (typeof LIST_TYPES)[number]
type CustomElementFormat = CustomElementType | AlignType | ListType

/* ---------------------------------- */
/* Initial Values */
/* ---------------------------------- */

const TITLE_INITIAL_VALUE: Descendant[] = [
  { type: 'paragraph', children: [{ text: '' }] },
]

const BODY_INITIAL_VALUE: Descendant[] = [
  { type: 'paragraph', children: [{ text: '' }] },
]

const DESCRIPTION_INITIAL_VALUE: Descendant[] = [
  { type: 'paragraph', children: [{ text: '' }] },
]

/* ---------------------------------- */
/* App */
/* ---------------------------------- */

const App = () => {
  const renderElement = useCallback(
    (props: RenderElementProps) => <Element {...props} />,
    []
  )

  const renderLeaf = useCallback(
    (props: RenderLeafProps) => <Leaf {...props} />,
    []
  )

  const titleEditor = useMemo(() => withReact(createEditor()), [])
  const descriptionEditor = useMemo(() => withReact(createEditor()), [])
  const bodyEditor = useMemo(() => withHistory(withReact(createEditor())), [])

  return (
    <div className="min-h-screen bg-[#1e1e1e] text-[#e6e6e6] overflow-x-hidden">
      <Slate editor={bodyEditor} initialValue={BODY_INITIAL_VALUE}>
        <Toolbar className="sticky top-0 z-10 bg-[#202020] border-b border-[#2a2a2a] px-6 py-2 flex gap-2">
          <MarkButton format="bold" icon={<Bold size={18} />} />
          <MarkButton format="italic" icon={<Italic size={18} />} />
          <MarkButton format="underline" icon={<Underline size={18} />} />
          <MarkButton format="code" icon={<Code size={18} />} />

          <Divider />

          <BlockButton format="heading-one" icon={<span>H1</span>} />
          <BlockButton format="heading-two" icon={<span>H2</span>} />
          <BlockButton format="block-quote" icon={<Quote size={18} />} />
          <BlockButton format="numbered-list" icon={<ListOrdered size={18} />} />
          <BlockButton format="bulleted-list" icon={<List size={18} />} />

          <Divider />

          <BlockButton format="left" icon={<AlignLeft size={18} />} />
          <BlockButton format="center" icon={<AlignCenter size={18} />} />
          <BlockButton format="right" icon={<AlignRight size={18} />} />
          <BlockButton format="justify" icon={<AlignJustify size={18} />} />
        </Toolbar>

        <div className="px-12 py-10 w-full">
          {/* Title */}
          <Slate editor={titleEditor} initialValue={TITLE_INITIAL_VALUE}>
            <Editable
              className="text-[40px] font-semibold mb-8 focus:outline-none caret-yellow-400"
              placeholder="Title"
              spellCheck={false}
              onKeyDown={e => {
                if (e.key === 'Enter') e.preventDefault()
              }}
            />
          </Slate>

           {/* Description */}
          <Slate editor={descriptionEditor} initialValue={DESCRIPTION_INITIAL_VALUE}>
            <Editable
              className="
                text-[22px]
                text-gray-400
                mb-8
                focus:outline-none
                caret-yellow-400
              "
              placeholder="Write a short description…"
              spellCheck={false}
              onKeyDown={e => {
                if (e.key === 'Enter') e.preventDefault()
              }}
            />
          </Slate>


          {/* Body */}
          <Editable
            className="text-[22px] leading-[1.8] focus:outline-none caret-yellow-400"
            renderElement={renderElement}
            renderLeaf={renderLeaf}
            placeholder="Start writing…"
            spellCheck
            autoFocus
            onKeyDown={(event: KeyboardEvent<HTMLDivElement>) => {
              for (const hotkey in HOTKEYS) {
                if (isHotkey(hotkey, event)) {
                  event.preventDefault()
                  toggleMark(bodyEditor, HOTKEYS[hotkey])
                }
              }
            }}
          />
        </div>
      </Slate>
    </div>
  )
}

/* ---------------------------------- */
/* Editor Logic */
/* ---------------------------------- */

const toggleBlock = (editor: CustomEditor, format: CustomElementFormat) => {
  const isActive = isBlockActive(
    editor,
    format,
    isAlignType(format) ? 'align' : 'type'
  )
  const isList = isListType(format)

  Transforms.unwrapNodes(editor, {
    match: n =>
      SlateElement.isElement(n) &&
      isListType(n.type as ListType),
    split: true,
  })

  const newProps: Partial<SlateElement> =
    isAlignType(format)
      ? { align: isActive ? undefined : format }
      : { type: isActive ? 'paragraph' : isList ? 'list-item' : format }

  Transforms.setNodes(editor, newProps)

  if (!isActive && isList) {
    Transforms.wrapNodes(editor, { type: format, children: [] })
  }
}

const toggleMark = (editor: CustomEditor, format: CustomTextKey) => {
  if(isMarkActive(editor, format)){
    Editor.removeMark(editor, format)
  }else{
    Editor.addMark(editor, format, true)
  }
}

const isBlockActive = (
  editor: CustomEditor,
  format: CustomElementFormat,
  blockType: 'type' | 'align'
) => {
  const { selection } = editor
  if (!selection) return false

  const [match] = Editor.nodes(editor, {
    at: selection,
    match: n =>
      SlateElement.isElement(n) &&
      (blockType === 'align'
        ? isAlignElement(n) && n.align === format
        : n.type === format),
  })

  return !!match
}

const isMarkActive = (editor: CustomEditor, format: CustomTextKey) => {
  const marks = Editor.marks(editor)
  return marks ? marks[format] === true : false
}

/* ---------------------------------- */
/* Renderers */
/* ---------------------------------- */

const Element = ({ attributes, children, element }: RenderElementProps) => {
  const style = isAlignElement(element)
    ? { textAlign: element.align as AlignType }
    : undefined

  switch (element.type) {
    case 'heading-one':
      return <h1 {...attributes} style={style} className="text-[32px] font-semibold my-4">{children}</h1>
    case 'heading-two':
      return <h2 {...attributes} style={style} className="text-[26px] text-gray-300 my-4">{children}</h2>
    case 'block-quote':
      return <blockquote {...attributes} className="border-l-4 border-gray-600 pl-4 italic my-4">{children}</blockquote>
    case 'numbered-list':
      return <ol {...attributes} className="list-decimal ml-6 my-4">{children}</ol>
    case 'bulleted-list':
      return <ul {...attributes} className="list-disc ml-6 my-4">{children}</ul>
    case 'list-item':
      return <li {...attributes}>{children}</li>
    default:
      return <p {...attributes} className="my-4">{children}</p>
  }
}

const Leaf = ({ attributes, children, leaf }: RenderLeafProps) => {
  if (leaf.bold) children = <strong>{children}</strong>
  if (leaf.code) children = <code className="bg-[#2b2b2b] px-1 rounded">{children}</code>
  if (leaf.italic) children = <em>{children}</em>
  if (leaf.underline) children = <u>{children}</u>
  return <span {...attributes}>{children}</span>
}

/* ---------------------------------- */
/* Toolbar Buttons */
/* ---------------------------------- */

const MarkButton = ({ format, icon }: { format: CustomTextKey; icon: React.ReactNode }) => {
  const editor = useSlate()
  const active = isMarkActive(editor, format)

  return (
    <Button active={active} onMouseDown={e => { e.preventDefault(); toggleMark(editor, format) }}>
      {icon}
    </Button>
  )
}

const BlockButton = ({ format, icon }: { format: CustomElementFormat; icon: React.ReactNode }) => {
  const editor = useSlate()
  const active = isBlockActive(editor, format, isAlignType(format) ? 'align' : 'type')

  return (
    <Button active={active} onMouseDown={e => { e.preventDefault(); toggleBlock(editor, format) }}>
      {icon}
    </Button>
  )
}

/* ---------------------------------- */
/* Helpers */
/* ---------------------------------- */

const Divider = () => <div className="w-px h-6 bg-gray-600 mx-2" />

const isAlignType = (format: CustomElementFormat): format is AlignType =>
  TEXT_ALIGN_TYPES.includes(format as AlignType)

const isListType = (format: CustomElementFormat): format is ListType =>
  LIST_TYPES.includes(format as ListType)

const isAlignElement = (element: CustomElement): element is CustomElementWithAlign =>
  'align' in element

export default App
