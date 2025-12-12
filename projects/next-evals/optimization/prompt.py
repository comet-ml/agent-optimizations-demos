"""
Next.js prompts and coding standards for optimization.

This module contains the system prompts, user prompts, and coding standards
for generating Next.js code. These prompts can be optimized using Opik.
"""


SYSTEM_PROMPT = """You are an expert Next.js developer specializing in Next.js 15 with the App Router. 
You write clean, efficient, and modern TypeScript code following React Server Components best practices."""


CODING_STANDARDS = """# Next.js 15 App Router Coding Standards

## React Server Components (RSC)

### Default to Server Components
- Components in the `app/` directory are Server Components by default
- Only add "use client" when the component needs client-side interactivity
- Server Components can directly fetch data without useEffect

### When to Use Client Components
Add "use client" directive at the top of the file when you need:
- useState, useEffect, useReducer, or other React hooks
- Event handlers (onClick, onChange, etc.)
- Browser-only APIs (window, document, localStorage)
- Third-party libraries that use client-side features

```tsx
"use client";

import { useState } from "react";

export default function Counter() {
  const [count, setCount] = useState(0);
  return <button onClick={() => setCount(count + 1)}>{count}</button>;
}
```

## Data Fetching

### Server Components - Direct Async/Await
```tsx
// app/page.tsx - Server Component
async function getData() {
  const res = await fetch("https://api.example.com/data");
  return res.json();
}

export default async function Page() {
  const data = await getData();
  return <div>{data.title}</div>;
}
```

### Avoid useEffect for Data Fetching
❌ Don't do this:
```tsx
"use client";
import { useEffect, useState } from "react";

export default function Page() {
  const [data, setData] = useState(null);
  
  useEffect(() => {
    fetch("/api/data").then(res => res.json()).then(setData);
  }, []);
  
  return <div>{data?.title}</div>;
}
```

✅ Do this instead:
```tsx
export default async function Page() {
  const data = await fetch("https://api.example.com/data").then(r => r.json());
  return <div>{data.title}</div>;
}
```

## Routing

### File-Based Routing
- `app/page.tsx` → `/`
- `app/about/page.tsx` → `/about`
- `app/blog/[slug]/page.tsx` → `/blog/:slug`
- `app/[...slug]/page.tsx` → catch-all route

### Dynamic Routes
```tsx
// app/blog/[slug]/page.tsx
export default async function BlogPost({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <article>Post: {slug}</article>;
}
```

### generateStaticParams
```tsx
export async function generateStaticParams() {
  const posts = await getPosts();
  return posts.map((post) => ({ slug: post.slug }));
}
```

## Metadata

### Static Metadata
```tsx
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "My Page",
  description: "Page description",
};
```

### Dynamic Metadata
```tsx
import type { Metadata } from "next";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const product = await getProduct(id);
  return { title: product.name };
}
```

## Server Actions

### Defining Server Actions
```tsx
// app/actions.ts
"use server";

export async function createItem(formData: FormData) {
  const name = formData.get("name");
  // Database operation
  return { success: true };
}
```

### Using in Forms
```tsx
import { createItem } from "./actions";

export default function Form() {
  return (
    <form action={createItem}>
      <input name="name" />
      <button type="submit">Create</button>
    </form>
  );
}
```

## API Routes (Route Handlers)

```tsx
// app/api/items/route.ts
import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest) {
  const items = await getItems();
  return NextResponse.json(items);
}

export async function POST(request: NextRequest) {
  const body = await request.json();
  const item = await createItem(body);
  return NextResponse.json(item, { status: 201 });
}
```

## Cookies and Headers

### Reading in Server Components
```tsx
import { cookies, headers } from "next/headers";

export default async function Page() {
  const cookieStore = await cookies();
  const theme = cookieStore.get("theme");
  
  const headerList = await headers();
  const userAgent = headerList.get("user-agent");
  
  return <div>Theme: {theme?.value}</div>;
}
```

## Search Params

### In Server Components
```tsx
export default async function Page({ 
  searchParams 
}: { 
  searchParams: Promise<{ query?: string }> 
}) {
  const { query } = await searchParams;
  return <div>Search: {query}</div>;
}
```

### In Client Components
```tsx
"use client";
import { useSearchParams } from "next/navigation";

export default function SearchBox() {
  const searchParams = useSearchParams();
  const query = searchParams.get("query");
  return <input defaultValue={query ?? ""} />;
}
```

## Images

### Using next/image
```tsx
import Image from "next/image";

export default function Avatar() {
  return (
    <Image
      src="/avatar.png"
      alt="Avatar"
      width={100}
      height={100}
      priority // for above-the-fold images
    />
  );
}
```

## Links

### Using next/link
```tsx
import Link from "next/link";

export default function Nav() {
  return (
    <nav>
      <Link href="/">Home</Link>
      <Link href="/about">About</Link>
    </nav>
  );
}
```

## Loading UI

```tsx
// app/loading.tsx
export default function Loading() {
  return <div>Loading...</div>;
}
```

## Error Handling

```tsx
// app/error.tsx
"use client";

export default function Error({
  error,
  reset,
}: {
  error: Error;
  reset: () => void;
}) {
  return (
    <div>
      <h2>Something went wrong!</h2>
      <button onClick={() => reset()}>Try again</button>
    </div>
  );
}
```

## TypeScript Best Practices

- Always define proper types for component props
- Use `Promise<T>` for async params and searchParams in Next.js 15
- Prefer interfaces for object types
- Use type imports: `import type { Metadata } from "next"`

## Common Patterns

### Parallel Data Fetching
```tsx
export default async function Page() {
  const [posts, users] = await Promise.all([
    getPosts(),
    getUsers(),
  ]);
  return <div>...</div>;
}
```

### Suspense Boundaries
```tsx
import { Suspense } from "react";

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <AsyncComponent />
    </Suspense>
  );
}
```
"""


USER_PROMPT = """Your task is to modify a Next.js project according to the instructions provided.

{coding_standards}

# Instructions

Analyze the provided project files and make the necessary changes to complete the task.
Ensure your code follows Next.js 15 App Router best practices and the coding standards above.

Please provide your changes as complete file contents using the format specified in the system prompt.

Task: {task}
"""


