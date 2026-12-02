# The Complete C Programming Course (Beginner to Systems Mastery)

> **Language Standard Baseline:** ISO C17 (ISO/IEC 9899:2018), with explicit callouts for C99, C11, and C23 (ISO/IEC 9899:2024) features.
> **Goal:** Master the C programming language from first principles to memory-safe, production-grade systems engineering—without myths, undefined behavior traps, or outdated habits.

## Course Roadmap

| Module | Topic | Core Outcomes | 
| ----- | ----- | ----- | 
| **0** | Foundations, Standards & Toolchain | Understand ISO C versions, the 4-stage compilation pipeline, and modern compiler flags. | 
| **1** | Program Structure & Safe I/O | Write standard-compliant programs, format output accurately, and parse input safely. | 
| **2** | Data Types, Representation & Conversions | Master integer widths, IEEE 754 floats, endianness, and implicit conversion rules. | 
| **3** | Operators, Evaluation Order & Bitwise Idioms | Avoid sequence-point UB and write clean, portable bit-manipulation code. | 
| **4** | Control Flow & Cleanup Patterns | Use branching, loops, and structured `goto` cleanup idioms. | 
| **5** | Functions, Scope, Storage & Linkage | Control symbol visibility, lifetimes, qualifiers (`const`, `volatile`, `restrict`), and variadics. | 
| **6** | Arrays & C Strings | Master memory layout, pointer decay rules, and bounds-safe string processing. | 
| **7** | Pointers & The C Memory Model | Conquer pointer arithmetic, function pointers, `const` reading rules, and strict aliasing. | 
| **8** | Dynamic Memory Management | Manage heap allocations safely, prevent memory bugs, and build a custom arena allocator. | 
| **9** | Structs, Unions, Enums & Opaque Types | Optimize memory alignment, build tagged unions, and encapsulate modules cleanly. | 
| **10** | Preprocessor & Multi-File Architecture | Write hygienic macros, use `_Generic`/`static_assert`, and structure scalable projects. | 
| **11** | File I/O & Error Handling | Handle text/binary streams, buffering, `errno`, and defensive error propagation. | 
| **12** | Core Data Structures in C | Build reusable dynamic arrays, linked lists, and hash tables from scratch. | 
| **13** | Concurrency, Atomics & Signals | Use C11 threads, mutexes, atomics, and async-signal-safe patterns. | 
| **14** | Undefined Behavior, Security & Tooling | Identify and eliminate UB with sanitizers, Valgrind, and defensive integer checks. | 
| **15** | Modern C (C11–C23) & Capstone Projects | Adopt modern C idioms and test your mastery with progressive engineering projects. | 

## Module 0: Foundations, Standards & Toolchain

### 0.1 What Makes C Unique

C is a statically typed, compiled, procedural systems programming language created by Dennis Ritchie at Bell Labs in 1972. It maps closely to machine instructions and hardware memory while remaining portable across architectures. C gives you:

* **Deterministic performance:** No garbage collector pauses, no hidden runtime allocations.

* **Direct memory control:** Explicit stack vs. heap allocation, byte-level layout control, and pointer arithmetic.

* **Universal ABI:** Virtually every OS kernel (Linux, Windows, macOS), embedded firmware stack, and language FFI (Python, Rust, Go, JavaScript) speaks the C Application Binary Interface (ABI).

### 0.2 ISO C Standards Evolution

| Standard | Year | Key Additions | 
| ----- | ----- | ----- | 
| **C89 / C90** | 1989/1990 | First ANSI/ISO standard; function prototypes, `const`, `volatile`, standard library. | 
| **C99** | 1999 | `//` comments, `<stdint.h>`, `<stdbool.h>`, mixed declarations/code, designated initializers, `inline`, `restrict`, flexible array members, VLAs. | 
| **C11** | 2011 | `<stdatomic.h>`, `<threads.h>`, `_Generic`, `_Static_assert`, `_Alignas`/`_Alignof`, `aligned_alloc`, anonymous structs/unions, removal of `gets()`. | 
| **C17 / C18** | 2018 | Bug-fix release for C11 (no new language features; defect report resolutions). Widely supported baseline. | 
| **C23** | 2024 | `nullptr`, `bool`/`true`/`false` as keywords, `constexpr`, `typeof`, `#embed`, `[[nodiscard]]`, `<stdbit.h>`, `<stdckdint.h>`, `0b` binary literals, digit separators (`1'000'000`), `enum` fixed underlying types, K&R function definitions removed. | 

### 0.3 The Four Stages of Compilation

When you compile `main.c` into an executable, the compiler driver orchestrates four distinct stages:

1. **Preprocessing (`-E`):** Expands `#include` directives, substitutes `#define` macros, evaluates `#if` blocks, and strips comments. Produces a translation unit (`.i`).

2. **Compilation (`-S`):** Parses C syntax, checks types, optimizes intermediate representation (IR), and emits target assembly (`.s`).

3. **Assembly (`-c`):** Translates assembly into machine code object files (`.o`), containing unresolved external symbols.

4. **Linking:** Combines object files and static/shared libraries (`libc`, `libm`) to resolve all symbols and produce the final executable binary.

```
# Inspect each stage individually (GCC / Clang):
gcc -E main.c -o main.i          # 1. Preprocessed C
gcc -S main.i -o main.s          # 2. Assembly
gcc -c main.s -o main.o          # 3. Object file
gcc main.o -o app                # 4. Linked executable

```

### 0.4 Recommended Development Flags

Always compile with strict warnings and sanitizers during development:

```
# Development build (catches memory errors & UB at runtime):
gcc -std=c17 -Wall -Wextra -Wpedantic -Wshadow -Wconversion -g -O1 \
    -fsanitize=address,undefined main.c -o app

# Release build (optimized, NDEBUG disables assert()):
gcc -std=c17 -Wall -Wextra -Wpedantic -O2 -DNDEBUG main.c -o app

```

> **Note:** On platforms where math functions from `<math.h>` are in a separate library (such as Linux with glibc), append `-lm` at the end of the link command: `gcc main.c -o app -lm`.

## Module 1: Program Structure, Basic I/O & Execution Model

### 1.1 Anatomy of a Minimal C Program

```
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    printf("Hello, C!\n");
    return EXIT_SUCCESS;
}

```

Key rules:

* `#include <stdio.h>` declares standard I/O functions (`printf`, `fgets`, etc.).

* `int main(void)` is the standard entry point when command-line arguments are not used. Always write `(void)` in C17 and earlier—writing `int main()` in pre-C23 C means "unspecified parameters", not "zero parameters" (C23 changed `()` to mean `(void)`).

* To accept command-line arguments, use `int main(int argc, char *argv[])` (or `char **argv`). `argc` is the argument count (at least 1 in hosted environments, where `argv[0]` is typically the program name), and `argv[argc]` is guaranteed to be `NULL`.

* `main` must return `int`. `EXIT_SUCCESS` (`0`) indicates success; `EXIT_FAILURE` indicates failure. Never declare `void main()`.

### 1.2 Standard Output (`printf`, `fprintf`, `snprintf`)

`printf` writes formatted output to `stdout`. `fprintf` targets any `FILE *` stream (e.g., `stderr`). `snprintf` writes safely into a bounded `char` buffer.

#### Essential Format Specifiers

| Specifier | Expected Argument Type | Example Output | 
| ----- | ----- | ----- | 
| `%d` or `%i` | `int` (signed decimal) | `-42` | 
| `%u` | `unsigned int` (unsigned decimal) | `42` | 
| `%ld` / `%lu` | `long` / `unsigned long` | `100000` | 
| `%lld` / `%llu` | `long long` / `unsigned long long` | `9000000000` | 
| `%zu` | `size_t` | `16` | 
| `%td` | `ptrdiff_t` | `-4` | 
| `%x` / `%X` | `unsigned int` (hex lowercase / uppercase) | `2a` / `2A` | 
| `%#x` | `unsigned int` (hex with `0x` prefix) | `0x2a` | 
| `%f` | `double` (`float` is promoted to `double`) | `3.141593` | 
| `%.2f` | `double` (rounded to 2 decimal places) | `3.14` | 
| `%e` / `%g` | `double` (scientific / shortest representation) | `3.14e+00` | 
| `%Lf` | `long double` | `3.141593` | 
| `%c` | `int` (printed as `unsigned char`) | `A` | 
| `%s` | `const char *` (null-terminated string) | `hello` | 
| `%p` | `const void *` (pointer address; cast non-`void *`) | `0x7ffd...` | 
| `%%` | (none) literal percent sign | `%` | 

For fixed-width integers from `<stdint.h>`, use `<inttypes.h>` macros:

```
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

int main(void) {
    int64_t count = 9000000000LL;
    uint32_t mask = 0xDEADBEEFU;
    printf("count = %" PRId64 ", mask = 0x%" PRIX32 "\n", count, mask);
    return 0;
}

```

> **Critical Rule:** Passing the wrong argument type for a `printf` specifier is **Undefined Behavior (UB)**. Always cast pointers to `(const void *)` when using `%p`.

### 1.3 Safe Standard Input (`fgets` + `strtol` / `strtod`)

Avoid `scanf("%s", buf)` without a field width (buffer overflow!) and avoid raw `scanf("%d", &x)` for interactive input (leaves invalid characters and trailing newlines in `stdin`, causing infinite loops).

The robust C pattern is: **read a line with `fgets`, then parse it with `strtol` / `strtod`**.

```
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

bool read_int(const char *prompt, int *out_value) {
    char buf[128];
    printf("%s", prompt);
    if (fgets(buf, sizeof(buf), stdin) == NULL) {
        return false; // EOF or read error
    }

    errno = 0;
    char *end = NULL;
    long val = strtol(buf, &end, 10);

    // Check for no digits consumed, trailing garbage, or out-of-range values
    if (end == buf || (*end != '\n' && *end != '\0')) {
        return false;
    }
    if (errno == ERANGE || val < INT_MIN || val > INT_MAX) {
        return false;
    }

    *out_value = (int)val;
    return true;
}

```

## Module 2: Data Types, Representation & Conversions

### 2.1 Fundamental Types & Minimum Guarantees

C defines **minimum ranges**, not exact bit widths, for built-in integer types:

| Type | Minimum Width | Guaranteed Range (Minimum) | 
| ----- | ----- | ----- | 
| `char` | 8 bits (`CHAR_BIT >= 8`) | Signed (`-127..127`) or Unsigned (`0..255`) — **implementation-defined** | 
| `signed char` | 8 bits | `-127` to `127` (typically `-128` to `127`) | 
| `unsigned char` | 8 bits | `0` to `255` | 
| `short` | 16 bits | `-32,767` to `32,767` | 
| `int` | 16 bits (32 on modern LP64/LLP64) | `-32,767` to `32,767` | 
| `long` | 32 bits (64 on Linux/macOS LP64; 32 on Windows LLP64) | `-2,147,483,647` to `2,147,483,647` | 
| `long long` | 64 bits | `-9,223,372,036,854,775,807` to `+9,223,372,036,854,775,807` | 
| `_Bool` (`bool`) | At least 1 byte | `0` (`false`) or `1` (`true`) | 
| `float` | Typically 32-bit IEEE 754 | \~6–7 significant decimal digits | 
| `double` | Typically 64-bit IEEE 754 | \~15–17 significant decimal digits | 
| `long double` | At least `double` (64, 80, or 128 bits) | Platform-dependent | 

**Important:** `char`, `signed char`, and `unsigned char` are **three distinct types**. Never assume `char` is signed—on x86 it is usually signed, on ARM it is often unsigned!

### 2.2 Fixed-Width & Semantic Types (`<stdint.h>`, `<stddef.h>`)

Whenever exact bit width matters (file formats, network protocols, hardware registers), use `<stdint.h>`:

* **Exact width:** `int8_t`, `uint8_t`, `int16_t`, `uint16_t`, `int32_t`, `uint32_t`, `int64_t`, `uint64_t`.

* **Minimum / Fastest width:** `int_least32_t`, `int_fast32_t`.

* **Pointer-sized integers:** `intptr_t`, `uintptr_t` (optional, present on all modern systems).

* **Sizes and pointer differences (`<stddef.h>`):**

  * `size_t`: Unsigned integer type returned by `sizeof`; use for array indices and object sizes.

  * `ptrdiff_t`: Signed integer type for subtracting two pointers into the same array.

### 2.3 Floating-Point Pitfalls

IEEE 754 binary floating-point numbers cannot represent many decimal fractions exactly (e.g., `0.1 + 0.2 != 0.3`).

* Never compare floating-point numbers with `==` after arithmetic; compare against a relative/absolute tolerance:

```
#include <math.h>
#include <stdbool.h>

bool nearly_equal(double a, double b, double rel_eps, double abs_eps) {
    double diff = fabs(a - b);
    if (diff <= abs_eps) {
        return true;
    }
    double max_ab = fmax(fabs(a), fabs(b));
    return diff <= max_ab * rel_eps;
}

```

* For financial calculations, store integer minor units (e.g., cents in `int64_t`).

### 2.4 Implicit Conversions & Integer Promotions

C automatically converts operands in expressions according to strict rules:

1. **Integer Promotions:** Any integer type narrower than `int` (`_Bool`, `char`, `short`) is promoted to `int` (if `int` can represent all its values) or `unsigned int` before arithmetic.

2. **Usual Arithmetic Conversions:** If operands have different types, they are converted to a common type:

   * Floating-point wins over integers (`long double` > `double` > `float`).

   * Among integers of the same rank, `unsigned` wins over `signed`.

**Classic Trap — Mixing Signed and Unsigned:**

```
int a = -1;
unsigned int b = 1U;
// 'a' is converted to unsigned int (UINT_MAX, e.g. 4294967295)!
// Therefore (a < b) evaluates to FALSE (0)!

```

Always enable `-Wsign-compare` (included in `-Wextra`) and `-Wconversion` to catch these bugs at compile time.

### 2.5 Signed vs. Unsigned Overflow

* **Unsigned integer overflow** is **well-defined**: it wraps around modulo $2^N$ (e.g., `UINT_MAX + 1U == 0U`).

* **Signed integer overflow** is **Undefined Behavior (UB)**: the compiler is legally allowed to assume it never happens and optimize away overflow checks written *after* the operation.

## Module 3: Operators, Evaluation Order & Bitwise Idioms

### 3.1 Operator Precedence Summary (Highest to Lowest)

| Precedence | Category | Operators | Associativity | 
| ----- | ----- | ----- | ----- | 
| 1 | Postfix | `() [] -> . ++ --` (postfix) `(type){list}` | Left-to-right | 
| 2 | Unary | `++ --` (prefix) `+ - ! ~ (type) * & sizeof _Alignof` | Right-to-left | 
| 3 | Multiplicative | `* / %` | Left-to-right | 
| 4 | Additive | `+ -` | Left-to-right | 
| 5 | Shift | `<< >>` | Left-to-right | 
| 6 | Relational | `< <= > >=` | Left-to-right | 
| 7 | Equality | `== !=` | Left-to-right | 
| 8 | Bitwise AND | `&` | Left-to-right | 
| 9 | Bitwise XOR | `^` | Left-to-right | 
| 10 | Bitwise OR | \` | \` | 
| 11 | Logical AND | `&&` | Left-to-right | 
| 12 | Logical OR | \` |  | 
| 13 | Conditional | `?:` | Right-to-left | 
| 14 | Assignment | \`= += -= \*= /= %= <<= >>= &= ^= | =\` | 
| 15 | Comma | `,` | Left-to-right | 

> **Watch out:** Bitwise operators (`&`, `|`, `^`) have **lower** precedence than equality (`==`, `!=`)! Always parenthesize: `if ((flags & MASK) != 0)`.

### 3.2 Evaluation Order & Undefined Behavior

In C, the evaluation order of sub-expressions (including function arguments) is **unspecified**, except for specific operators that enforce a sequence point / sequenced-before relationship:

* `&&` and `||` (left operand evaluated first; short-circuiting)

* `?:` (condition evaluated first, then only the chosen branch)

* `,` (comma operator: left evaluated and discarded, then right)

* Full expressions (end of a statement `;`)

Modifying a scalar object more than once—or modifying and reading it for a value computation—without an intervening sequence point is **Undefined Behavior**:

```
int i = 0;
int x = i++ + ++i; // UNDEFINED BEHAVIOR! Never write this.
arr[i] = i++;      // UNDEFINED BEHAVIOR!

```

### 3.3 Essential Bitwise Idioms

Always perform bit shifts on **unsigned** types (`uint32_t`, `uint64_t`) to avoid UB from shifting into the sign bit or shifting negative numbers. Shifting by a negative count or a count $\ge$ the bit width of the promoted left operand is also **UB**.

```
#include <stdbool.h>
#include <stdint.h>

// Assume 0 <= bit < 32
static inline uint32_t bit_set(uint32_t x, unsigned bit)    { return x | (1U << bit); }
static inline uint32_t bit_clear(uint32_t x, unsigned bit)  { return x & ~(1U << bit); }
static inline uint32_t bit_toggle(uint32_t x, unsigned bit) { return x ^ (1U << bit); }
static inline bool     bit_test(uint32_t x, unsigned bit)   { return (x & (1U << bit)) != 0U; }

// Check if x is a power of two (x > 0)
static inline bool is_power_of_two(uint32_t x) {
    return x != 0U && (x & (x - 1U)) == 0U;
}

```

## Module 4: Control Flow & Cleanup Patterns

### 4.1 Branching (`if`, `switch`)

* Always use braces `{ ... }` for `if`/`else`/`for`/`while` bodies to prevent dangling-else and indentation bugs.

* In `switch`:

  * Every `case` label must be an integer constant expression.

  * Always include a `default:` branch.

  * End every non-empty `case` with `break;`, `return;`, or an explicit fallthrough comment/attribute (`/* fallthrough */` or C23 `[[fallthrough]];`).

### 4.2 Loops (`for`, `while`, `do-while`)

* Use `for (size_t i = 0; i < n; i++)` for counted iteration.

* **Unsigned reverse-loop idiom:** Never write `for (size_t i = n - 1; i >= 0; i--)` because `size_t` is unsigned and `i >= 0` is always true (infinite loop!). Instead:

```
for (size_t i = n; i-- > 0; ) {
    // Safely visits n-1, n-2, ..., 1, 0 even when n == 0
}

```

### 4.3 The Structured `goto` Cleanup Idiom

Because C lacks RAII/destructors, `goto cleanup` is the idiomatic, Linux-kernel-standard pattern for acquiring multiple resources cleanly without duplicated `free()`/`fclose()` calls:

```
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

bool process_file(const char *path) {
    bool ok = false;
    FILE *fp = NULL;
    char *buf = NULL;

    fp = fopen(path, "rb");
    if (!fp) {
        goto cleanup;
    }

    buf = malloc(4096);
    if (!buf) {
        goto cleanup;
    }

    size_t n = fread(buf, 1, 4096, fp);
    if (n == 0 && ferror(fp)) {
        goto cleanup;
    }

    ok = true;

cleanup:
    free(buf);          // free(NULL) is guaranteed to be a safe no-op
    if (fp) {
        fclose(fp);
    }
    return ok;
}

```

## Module 5: Functions, Scope, Storage Classes & Linkage

### 5.1 Pass-by-Value Semantics

C **always** passes arguments by value (copies them). To modify a caller's variable, pass its address (a pointer) by value and dereference it inside the function:

```
void swap_int(int *a, int *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

```

### 5.2 Scope, Storage Duration & Linkage

| Declaration Context | Scope | Storage Duration | Linkage | Default Initial Value | 
| ----- | ----- | ----- | ----- | ----- | 
| Local `int x;` | Block | Automatic (stack) | None | **Indeterminate** (garbage) | 
| Local `static int x;` | Block | Static (program lifetime) | None | Zero-initialized (`0`) | 
| File-scope `int x;` | File | Static | External (visible across `.c` files) | Zero-initialized (`0`) | 
| File-scope `static int x;` | File | Static | Internal (private to this `.c` file) | Zero-initialized (`0`) | 
| `extern int x;` | Block/File | Static | External (declaration only) | Defined elsewhere | 
| `_Thread_local int x;` | Block/File | Thread (per-thread lifetime) | Depends on `static`/`extern` | Zero-initialized (`0`) | 

**Best Practice:** Mark every helper function and file-scope variable that is not part of your public header API as `static`. This prevents symbol collisions at link time and enables better compiler optimizations.

### 5.3 Type Qualifiers

* `const`: Promises the object will not be modified through this identifier/pointer. Modifying a truly `const`-defined object by casting away `const` is **Undefined Behavior**.

* `volatile`: Tells the compiler that the object's value may change outside the program's control (hardware registers, memory-mapped I/O, `sig_atomic_t` in signal handlers). Prevents the compiler from caching reads or optimizing away writes. **Note:** `volatile` is *not* a thread synchronization mechanism—use `<stdatomic.h>` for threads.

* `restrict` (C99, pointers only): Promises the compiler that for the lifetime of the pointer, the pointed-to memory is not accessed through any other non-derived pointer. Enables vectorization and register caching (used in `memcpy`, unlike `memmove`). Violating `restrict` is **UB**.

### 5.4 Variadic Functions (`<stdarg.h>`)

Functions taking a variable number of arguments require at least one fixed parameter (in C17 and earlier; C23 allows zero fixed parameters). Note that **default argument promotions** apply: `char`/`short` promote to `int`, and `float` promotes to `double`.

```
#include <stdarg.h>
#include <stdio.h>

double average(int count, ...) {
    if (count <= 0) {
        return 0.0;
    }
    va_list args;
    va_start(args, count);
    double sum = 0.0;
    for (int i = 0; i < count; i++) {
        sum += va_arg(args, double);
    }
    va_end(args);
    return sum / count;
}

```

## Module 6: Arrays & C Strings

### 6.1 Memory Layout & Array-to-Pointer Decay

An array `int a[5]` is a contiguous block of `5 * sizeof(int)` bytes.
In most expressions, an array expression **decays** to a pointer to its first element (`&a[0]`, type `int *`).

**The 3 (plus 1) exceptions where an array does NOT decay:**

1. Operand of `sizeof`: `sizeof(a)` is `5 * sizeof(int)`, NOT `sizeof(int *)`.

2. Operand of unary `&`: `&a` has type `int (*)[5]` (pointer to the entire array of 5 `int`s), NOT `int **`.

3. Operand of `_Alignof` (`alignof`).

4. String literal used to initialize a `char` array: `char s[] = "hi";` has size `3` (`'h'`, `'i'`, `'\0'`).

Because arrays decay when passed to functions, **always pass the length explicitly**:

```
#include <stddef.h>

// 'int arr[]' in a parameter list is syntactic sugar for 'int *arr'
int sum_array(const int *arr, size_t len) {
    int total = 0;
    for (size_t i = 0; i < len; i++) {
        total += arr[i];
    }
    return total;
}

```

### 6.2 Multidimensional Arrays

C stores 2D arrays in **row-major order** (`m[0][0]`, `m[0][1]`, ..., `m[1][0]`). When passing a 2D array to a function, all dimensions except the first must be known:

```
void print_matrix(size_t rows, size_t cols, const int m[rows][cols]); // C99+ VLA parameter
// Or fixed column width:
void print_matrix_4(size_t rows, const int (*m)[4]);

```

### 6.3 C Strings & Safe String Operations

A C string is a `char` array terminated by a NUL byte (`'\0'`).

* **String literal:** `const char *s = "hello";` — lives in read-only static storage. Modifying `s[0] = 'H'` is **Undefined Behavior**.

* **Mutable copy:** `char s[] = "hello";` — copies 6 bytes onto the stack; safe to modify.

#### Key `<string.h>` Functions & Safety Rules

| Function | Purpose | Safety Notes | 
| ----- | ----- | ----- | 
| `strlen(s)` | Length excluding `'\0'` ($O(n)$) | `s` must be NUL-terminated. | 
| `strcmp(a, b)` / `strncmp(a, b, n)` | Lexicographical compare (`<0`, `0`, `>0`) | Returns `0` when equal—never write `if (strcmp(a, b))` expecting true on match! | 
| `memcpy(dst, src, n)` | Fast copy of `n` bytes | **UB** if `dst` and `src` overlap! | 
| `memmove(dst, src, n)` | Safe copy of `n` bytes | Handles overlapping regions safely. | 
| `memset(dst, val, n)` | Fill `n` bytes with `(unsigned char)val` | Do not use to zero-out secrets (compiler may optimize away); use `memset_explicit` (C23). | 
| `snprintf(dst, cap, fmt, ...)` | Bounded string formatting | Always NUL-terminates if `cap > 0`. Check `ret >= 0 && (size_t)ret < cap` for truncation. | 

**Never use:** `gets()` (removed in C11), `sprintf()` (unbounded), `strcpy()` / `strcat()` (unbounded). Prefer `snprintf()` or explicit length-tracked `memcpy()`.

## Module 7: Pointers & The C Memory Model

### 7.1 Pointer Fundamentals & Arithmetic

A pointer holds the memory address of an object (or `NULL`, or one-past-the-end of an array).

* Adding `k` to `T *p` advances the address by `k * sizeof(T)` bytes.

* Subtracting two pointers `p2 - p1` yields `ptrdiff_t` (number of elements between them) and is **only defined if both point into the same array** (or one past its end).

* Dereferencing `NULL`, an uninitialized pointer, a freed pointer, or a one-past-the-end pointer is **Undefined Behavior**.

### 7.2 Reading Complex `const` & Pointer Declarations (Right-to-Left Rule)

Read declarations starting from the variable name, moving right, then left:

| Declaration | Meaning | 
| ----- | ----- | 
| `int *p` | `p` is a pointer to `int`. | 
| `const int *p` (same as `int const *p`) | `p` is a pointer to `const int` (cannot modify `*p`; can reassign `p`). | 
| `int * const p` | `p` is a `const` pointer to `int` (can modify `*p`; cannot reassign `p`). | 
| `const int * const p` | `p` is a `const` pointer to `const int` (neither can change). | 
| `int *arr[10]` | `arr` is an array of 10 pointers to `int`. | 
| `int (*arr)[10]` | `arr` is a pointer to an array of 10 `int`s. | 
| `int (*fn)(double, char)` | `fn` is a pointer to a function taking `(double, char)` returning `int`. | 

### 7.3 Function Pointers & Callbacks (`qsort` Example)

Function pointers enable polymorphism, callbacks, and state machines in C.

```
#include <stdio.h>
#include <stdlib.h>

static int compare_ints_asc(const void *lhs, const void *rhs) {
    int a = *(const int *)lhs;
    int b = *(const int *)rhs;
    // Avoid (a - b) because it can overflow for INT_MIN - INT_MAX!
    return (a > b) - (a < b);
}

int main(void) {
    int nums[] = {42, -7, 19, 0, -7, 100};
    size_t n = sizeof(nums) / sizeof(nums[0]);

    qsort(nums, n, sizeof(nums[0]), compare_ints_asc);

    for (size_t i = 0; i < n; i++) {
        printf("%d%s", nums[i], (i + 1 < n) ? " " : "\n");
    }
    return 0;
}

```

### 7.4 Strict Aliasing & Safe Type Punning

Under the **strict aliasing rule**, accessing an object of effective type `T1` through a pointer of an incompatible type `T2 *` (for example, `*(uint32_t *)&my_float`) is **Undefined Behavior**.

* **Exception:** `char *`, `signed char *`, and `unsigned char *` may alias any object's raw bytes.

* **Portable Type Punning:** Use `memcpy`—modern compilers optimize it down to a single register move with zero overhead:

```
#include <stdint.h>
#include <string.h>

uint32_t float_to_bits(float f) {
    uint32_t bits = 0;
    memcpy(&bits, &f, sizeof(bits));
    return bits;
}

```

## Module 8: Dynamic Memory Management

### 8.1 Process Memory Layout

| Segment | Contents | Lifetime | 
| ----- | ----- | ----- | 
| **Text (Code)** | Compiled machine instructions (read-only) | Program lifetime | 
| **ROData** | String literals, `const` globals (read-only) | Program lifetime | 
| **Data** | Initialized global and `static` variables | Program lifetime | 
| **BSS** | Zero-initialized global and `static` variables | Program lifetime | 
| **Heap** | Dynamic allocations (`malloc`, `calloc`, `realloc`) | Manual (`malloc` to `free`) | 
| **Stack** | Function call frames, local variables, return addresses | Automatic (function scope) | 

### 8.2 Standard Allocators (`<stdlib.h>`)

* `void *malloc(size_t size)`: Allocates `size` uninitialized bytes. Returns `NULL` on failure.

* `void *calloc(size_t nmemb, size_t size)`: Allocates `nmemb * size` bytes, zero-initialized, and checks for multiplication overflow.

* `void *realloc(void *ptr, size_t new_size)`: Resizes an existing allocation. **Always assign the result to a temporary pointer**—if `realloc` fails, it returns `NULL` and leaves the original block intact; overwriting `ptr` directly leaks the original block!

* `void *aligned_alloc(size_t alignment, size_t size)` (C11): Allocates `size` bytes aligned to `alignment` (a valid power of two; in C11 `size` must be a multiple of `alignment`, relaxed in C17).

* `void free(void *ptr)`: Releases memory allocated by the above. `free(NULL)` is a safe no-op.

**Safe Allocation Idioms:**

```
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

// 1. Prefer sizeof(*ptr) over sizeof(Type) so refactoring the type cannot cause a mismatch
int *nums = malloc(100 * sizeof(*nums)); // Do NOT cast malloc() in C!
if (!nums) {
    // handle OOM
}

// 2. Always check for overflow before multiplying counts (or use calloc)
size_t count = 1000;
if (count <= SIZE_MAX / sizeof(*nums)) {
    int *tmp = realloc(nums, count * sizeof(*nums));
    if (tmp) {
        nums = tmp;
    } else {
        // 'nums' is still valid and must still be freed!
    }
}

free(nums);
nums = NULL; // Prevents accidental dangling-pointer reuse

```

> **Why not cast `malloc` in C?** In C, `void *` converts implicitly to any object pointer type. Casting `malloc` is redundant and historically hid bugs when `<stdlib.h>` was forgotten in C89.

### 8.3 Common Heap Memory Bugs

| Bug | Cause | Prevention | 
| ----- | ----- | ----- | 
| **Memory Leak** | Allocating memory and losing all pointers to it before `free()`. | Establish clear ownership; use `goto cleanup`; test with ASan/Valgrind. | 
| **Use-After-Free (UAF)** | Reading/writing memory after `free(p)`. | Set `p = NULL` after `free(p)`; avoid shared raw ownership. | 
| **Double Free** | Calling `free(p)` twice on the same non-`NULL` address. | Set `p = NULL` immediately after `free(p)`. | 
| **Heap Buffer Overflow** | Writing past the allocated byte count. | Track `(ptr, len, cap)` together; check bounds before writes. | 
| **Uninitialized Read** | Reading bytes from `malloc()` before writing to them. | Use `calloc()` or explicitly initialize every element. | 

### 8.4 Custom Arena (Bump) Allocator

For phases that allocate many small objects and free them all at once (parsers, HTTP requests, game frames), an arena allocator eliminates per-object `free()` overhead and memory leaks:

```
#include <stdalign.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
    unsigned char *base;
    size_t capacity;
    size_t offset;
} Arena;

Arena arena_create(size_t capacity) {
    Arena a = { .base = malloc(capacity), .capacity = 0, .offset = 0 };
    if (a.base) {
        a.capacity = capacity;
    }
    return a;
}

void *arena_alloc(Arena *a, size_t size, size_t align) {
    // Round offset up to next multiple of 'align' (power of two)
    size_t aligned = (a->offset + (align - 1)) & ~(align - 1);
    if (aligned > a->capacity || size > a->capacity - aligned) {
        return NULL;
    }
    void *ptr = a->base + aligned;
    a->offset = aligned + size;
    return ptr;
}

void arena_reset(Arena *a) {
    a->offset = 0;
}

void arena_destroy(Arena *a) {
    free(a->base);
    a->base = NULL;
    a->capacity = 0;
    a->offset = 0;
}

```

## Module 9: Structs, Unions, Enums & Opaque Types

### 9.1 Structs, Designated Initializers & Alignment

A `struct` groups heterogeneous fields. The compiler may insert **padding bytes** between fields and at the end of the struct so every field satisfies its alignment requirement (`_Alignof(T)`).

* **Optimization tip:** Order struct fields from largest alignment to smallest to minimize wasted padding bytes.

* **Designated initializers (C99):** Initialize fields by name; any omitted fields are automatically zero-initialized.

```
#include <inttypes.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

typedef struct {
    uint64_t id;      // 8 bytes, align 8
    double   score;   // 8 bytes, align 8
    uint32_t flags;   // 4 bytes, align 4
    uint8_t  grade;   // 1 byte,  align 1 (+ 3 bytes tail padding -> total 24)
} Student;

void print_student(const Student *s) {
    printf("Student #%" PRIu64 ": score=%.2f grade=%u\n",
           s->id, s->score, (unsigned)s->grade);
}

```

> **Warning:** Never compare two structs with `memcmp(&a, &b, sizeof(a))` because padding bytes can hold indeterminate garbage values. Write a field-by-field comparison function instead.

### 9.2 Flexible Array Members (C99)

To store a variable-length payload inline at the end of a heap-allocated struct (a single `malloc` instead of two), place an incomplete array `T data[];` as the **last** member:

```
#include <stddef.h>
#include <stdlib.h>

typedef struct {
    size_t len;
    double values[]; // Flexible array member (does not add to sizeof(Vector))
} Vector;

Vector *vector_create(size_t len) {
    Vector *v = malloc(sizeof(*v) + len * sizeof(v->values[0]));
    if (!v) {
        return NULL;
    }
    v->len = len;
    return v;
}

```

### 9.3 Tagged Unions (Discriminated Unions)

A `union` overlays all members at the same memory address (size = largest member, aligned to strictest member). Pairing a `union` with an `enum` tag creates a type-safe sum type:

```
#include <stdint.h>
#include <stdio.h>

typedef enum {
    VAL_INT,
    VAL_DOUBLE,
    VAL_STRING
} ValueKind;

typedef struct {
    ValueKind kind;
    union {
        int64_t i;
        double d;
        const char *s;
    } as;
} Value;

void value_print(Value v) {
    switch (v.kind) {
        case VAL_INT:    printf("%lld\n", (long long)v.as.i); break;
        case VAL_DOUBLE: printf("%g\n", v.as.d); break;
        case VAL_STRING: printf("%s\n", v.as.s); break;
    }
}

```

### 9.4 Opaque Pointers (Encapsulation in C)

To hide implementation details and preserve ABI stability across library versions, forward-declare the `struct` in the public header and define its fields only in the `.c` file:

```
// counter.h (Public API)
#ifndef COUNTER_H
#define COUNTER_H

typedef struct Counter Counter; // Incomplete type: callers can only hold Counter *

Counter *counter_create(int initial);
void     counter_inc(Counter *c);
int      counter_value(const Counter *c);
void     counter_destroy(Counter *c);

#endif

```

## Module 10: The C Preprocessor & Modular Architecture

### 10.1 Header Guards & Modular Design

Every `.h` file must have an **include guard** so including it multiple times in a translation unit never causes duplicate definition errors:

```
#ifndef MYPROJECT_MATH_UTILS_H
#define MYPROJECT_MATH_UTILS_H

// Declarations only (never put non-inline function definitions or
// non-static global variable definitions in headers!)

#endif // MYPROJECT_MATH_UTILS_H

```

### 10.2 Writing Hygienic Macros (and When to Avoid Them)

Prefer `const` / `enum` constants and `static inline` functions over macros whenever possible—functions are type-checked and evaluate arguments once.

When you *must* write a macro:

1. Parenthesize every parameter and the entire macro expansion: `#define SQUARE(x) ((x) * (x))` (and beware `SQUARE(i++)` evaluates `i++` twice!).

2. Wrap multi-statement macros in `do { ... } while (0)` so they behave as a single statement inside `if`/`else` blocks:

```
#define LOG_ERR(fmt, ...)                                                 \
    do {                                                                  \
        fprintf(stderr, "[ERROR] %s:%d (%s): " fmt "\n",                  \
                __FILE__, __LINE__, __func__, ##__VA_ARGS__);             \
    } while (0)

```

> **Portability Note:** `##__VA_ARGS__` (to swallow a trailing comma when zero variadic args are passed) is a widely supported GNU/Clang/MSVC extension; ISO C23 standardized `__VA_OPT__(,)` for strict portability.

### 10.3 Compile-Time Assertions & Type-Generic Selection (C11)

* `_Static_assert(expr, "msg")` (or `static_assert` via `<assert.h>`, keyword in C23) verifies invariants at compile time with zero runtime cost:

  ```
  _Static_assert(sizeof(uint32_t) == 4, "uint32_t must be 4 bytes");
  
  ```

* `_Generic` (C11) dispatches at compile time based on an expression's type:

  ```
  #define TYPE_NAME(x) _Generic((x), \
      int: "int",                    \
      double: "double",              \
      char *: "char *",              \
      default: "other")
  
  ```

### 10.4 Clean Multi-File Project Layout & Makefile

```
project/
├── include/
│   └── vec.h          # Public declarations
├── src/
│   ├── main.c         # Entry point
│   └── vec.c          # Implementation
├── tests/
│   └── test_vec.c     # Unit tests
└── Makefile

```

Minimal portable `Makefile`:

```
CC      := gcc
CFLAGS  := -std=c17 -Wall -Wextra -Wpedantic -Iinclude -g -O1
LDFLAGS :=

SRCS    := src/main.c src/vec.c
OBJS    := $(SRCS:.c=.o)
TARGET  := app

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) $^ -o $@ $(LDFLAGS)

%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS) $(TARGET)

```

## Module 11: File I/O & Error Handling

### 11.1 Streams, Modes & Binary vs. Text I/O

| Mode | Meaning | File Exists? | File Missing? | 
| ----- | ----- | ----- | ----- | 
| `"r"` / `"rb"` | Read | Opens at start | Returns `NULL` | 
| `"w"` / `"wb"` | Write | **Truncates to 0 bytes** | Creates new file | 
| `"a"` / `"ab"` | Append | Writes always at end | Creates new file | 
| `"r+"` / `"rb+"` | Read + Write | Opens at start | Returns `NULL` | 
| `"w+"` / `"wb+"` | Read + Write | **Truncates to 0 bytes** | Creates new file | 

Always open binary files with `"rb"` / `"wb"` (critical on Windows where text mode translates `\n` $\leftrightarrow$ `\r\n`).

### 11.2 Complete Safe File Copy Example

```
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

bool copy_file(const char *src_path, const char *dst_path) {
    bool ok = false;
    FILE *in = fopen(src_path, "rb");
    if (!in) {
        fprintf(stderr, "Failed to open '%s': %s\n", src_path, strerror(errno));
        return false;
    }

    FILE *out = fopen(dst_path, "wb");
    if (!out) {
        fprintf(stderr, "Failed to open '%s': %s\n", dst_path, strerror(errno));
        fclose(in);
        return false;
    }

    unsigned char buf[8192];
    size_t nread = 0;
    while ((nread = fread(buf, 1, sizeof(buf), in)) > 0) {
        if (fwrite(buf, 1, nread, out) != nread) {
            fprintf(stderr, "Write error on '%s': %s\n", dst_path, strerror(errno));
            goto cleanup;
        }
    }

    if (ferror(in)) {
        fprintf(stderr, "Read error on '%s': %s\n", src_path, strerror(errno));
        goto cleanup;
    }

    ok = true;

cleanup:
    if (fclose(out) != 0) {
        ok = false; // Always check fclose() on output streams (flush can fail!)
    }
    fclose(in);
    return ok;
}

```

### 11.3 Error Handling Patterns in C

1. **Return status codes** (`enum ErrorCode` or `bool`) and return results via out-parameters (`int *out`).

2. **Never use `while (!feof(fp))`:** `feof()` only becomes true *after* a read attempt hits EOF. Always check the return value of `fgets()`, `fread()`, or `fgetc()` directly.

3. **Use `assert(condition)`** (`<assert.h>`) for programmer bugs/invariants—never for runtime input validation or side-effecting expressions (since `-DNDEBUG` removes `assert()` completely).

## Module 12: Core Data Structures in C

### 12.1 Dynamic Array (Amortized $O(1)$ Push)

```
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int   *data;
    size_t len;
    size_t cap;
} IntVec;

void intvec_init(IntVec *v) {
    v->data = NULL;
    v->len = 0;
    v->cap = 0;
}

void intvec_free(IntVec *v) {
    free(v->data);
    v->data = NULL;
    v->len = 0;
    v->cap = 0;
}

bool intvec_push(IntVec *v, int value) {
    if (v->len == v->cap) {
        size_t new_cap = (v->cap == 0) ? 8 : v->cap * 2;
        if (new_cap < v->cap || new_cap > SIZE_MAX / sizeof(*v->data)) {
            return false; // Overflow guard
        }
        int *tmp = realloc(v->data, new_cap * sizeof(*v->data));
        if (!tmp) {
            return false;
        }
        v->data = tmp;
        v->cap = new_cap;
    }
    v->data[v->len++] = value;
    return true;
}

int main(void) {
    IntVec v;
    intvec_init(&v);
    for (int i = 0; i < 10; i++) {
        if (!intvec_push(&v, i * i)) {
            intvec_free(&v);
            return EXIT_FAILURE;
        }
    }
    for (size_t i = 0; i < v.len; i++) {
        printf("%d%s", v.data[i], (i + 1 < v.len) ? ", " : "\n");
    }
    intvec_free(&v);
    return EXIT_SUCCESS;
}

```

### 12.2 Singly Linked List (Pointer-to-Pointer Removal Idiom)

Using a pointer-to-pointer (`Node **pp`) eliminates special-case code for removing the head node:

```
#include <stdbool.h>
#include <stdlib.h>

typedef struct Node {
    int value;
    struct Node *next;
} Node;

bool list_push_front(Node **head, int value) {
    Node *n = malloc(sizeof(*n));
    if (!n) {
        return false;
    }
    n->value = value;
    n->next = *head;
    *head = n;
    return true;
}

bool list_remove_first(Node **head, int target) {
    Node **curr = head;
    while (*curr != NULL) {
        if ((*curr)->value == target) {
            Node *victim = *curr;
            *curr = victim->next;
            free(victim);
            return true;
        }
        curr = &(*curr)->next;
    }
    return false;
}

void list_free(Node **head) {
    Node *curr = *head;
    while (curr != NULL) {
        Node *next = curr->next;
        free(curr);
        curr = next;
    }
    *head = NULL;
}

```

### 12.3 Hash Table Design Essentials

When implementing a hash table in C (string keys $\to$ values):

* **Hash function:** FNV-1a (64-bit) is fast, simple, and well-distributed for non-cryptographic tables:

  ```
  #include <stdint.h>
  
  uint64_t fnv1a_hash(const char *s) {
      uint64_t h = 14695981039346656037ULL;
      for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
          h ^= (uint64_t)(*p);
          h *= 1099511628211ULL;
      }
      return h;
  }
  
  ```

* **Collision resolution:** Separate chaining (array of linked-list buckets) or open addressing (linear probing / Robin Hood hashing with tombstone markers for deletion).

* **Load factor:** Resize (double bucket count and rehash) when `len / cap > 0.70` to maintain $O(1)$ average lookup.

## Module 13: Concurrency, Atomics & Signals

### 13.1 C11 Threads & Mutexes (`<threads.h>`)

C11 introduced a portable threading API (`<threads.h>`, optional—check `#ifndef __STDC_NO_THREADS__`). On POSIX systems (Linux/macOS), `<pthread.h>` (`-pthread`) is universally available and follows the same concepts.

```
// Compile on Linux/glibc: gcc -std=c17 -Wall -Wextra -pthread prog.c -o prog
#include <stdio.h>
#include <stdlib.h>
#include <threads.h>

typedef struct {
    mtx_t *lock;
    int   *counter;
    int    iterations;
} WorkerArgs;

static int worker(void *arg) {
    WorkerArgs *w = arg;
    for (int i = 0; i < w->iterations; i++) {
        mtx_lock(w->lock);
        (*w->counter)++;
        mtx_unlock(w->lock);
    }
    return 0;
}

int main(void) {
    mtx_t lock;
    if (mtx_init(&lock, mtx_plain) != thrd_success) {
        return EXIT_FAILURE;
    }

    int counter = 0;
    WorkerArgs args = { .lock = &lock, .counter = &counter, .iterations = 100000 };

    thrd_t t1, t2;
    thrd_create(&t1, worker, &args);
    thrd_create(&t2, worker, &args);

    thrd_join(t1, NULL);
    thrd_join(t2, NULL);
    mtx_destroy(&lock);

    printf("Final counter = %d\n", counter); // Guaranteed 200000
    return EXIT_SUCCESS;
}

```

### 13.2 Atomics (`<stdatomic.h>`, C11)

A **data race** (two threads accessing the same non-atomic memory location concurrently, with at least one write and no synchronization) is **Undefined Behavior**.
For simple counters or lock-free flags, use `<stdatomic.h>`:

* `atomic_int` / `atomic_bool`

* `atomic_fetch_add(&counter, 1)` (default: `memory_order_seq_cst`, sequentially consistent)

* `atomic_load_explicit(&flag, memory_order_acquire)` / `atomic_store_explicit(&flag, true, memory_order_release)` for producer-consumer handoffs.

### 13.3 Signals (`<signal.h>`)

Signal handlers interrupt execution asynchronously. Inside a signal handler:

* **Never** call `printf`, `malloc`, `free`, or lock a mutex (not async-signal-safe $\to$ deadlock or heap corruption).

* **Only** set a `volatile sig_atomic_t` flag and handle shutdown cleanly in your main loop:

```
#include <signal.h>

static volatile sig_atomic_t g_stop_requested = 0;

static void handle_sigint(int sig) {
    (void)sig;
    g_stop_requested = 1;
}

void install_signal_handler(void) {
    signal(SIGINT, handle_sigint);
}

```

## Module 14: Undefined Behavior, Security & Defensive C

### 14.1 Top Undefined Behaviors to Eliminate

| Category | Example of UB | Safe Alternative | 
| ----- | ----- | ----- | 
| **Signed Overflow** | `INT_MAX + 1` | Pre-check bounds before adding, or use C23 `<stdckdint.h>` (`ckd_add`). | 
| **Out-of-Bounds Access** | `a[n]` when `len == n` | Always validate `index < len`. | 
| **Null / Dangling Deref** | `*p` when `p == NULL` or freed | Check `if (p != NULL)`; null pointers after `free()`. | 
| **Uninitialized Read** | Reading local `int x;` before assignment | Always initialize at declaration (`int x = 0;`). | 
| **Invalid Bit Shift** | `1 << 32` (32-bit `int`), `x << -1`, `-1 << 2` | Shift unsigned types by `0 <= k < width`. | 
| **Strict Aliasing Violation** | `*(uint32_t *)&float_var` | Use `memcpy()` into a `uint32_t`. | 
| **Sequence Point Violation** | `a[i] = i++;` | Split into separate statements (`a[i] = i; i++;`). | 
| **Data Race** | Concurrent unsynchronized read+write | Protect with `mtx_t` or `<stdatomic.h>`. | 
| **Modifying String Literal** | `char *s = "abc"; s[0] = 'x';` | Declare `const char *s = "abc";` or use `char s[] = "abc";`. | 
| **Format Mismatch** | `printf("%d", size_t_var)` | Match exact specifier (`%zu` for `size_t`). | 

### 14.2 Safe Signed Integer Overflow Pre-Check (C17 Portable)

Because signed overflow is UB, you must check *before* performing the operation:

```
#include <limits.h>
#include <stdbool.h>

bool safe_add_int(int a, int b, int *out) {
    if ((b > 0 && a > INT_MAX - b) || (b < 0 && a < INT_MIN - b)) {
        return false; // Would overflow
    }
    *out = a + b;
    return true;
}

```

### 14.3 Essential Verification Tooling

| Tool | Purpose | Example Command | 
| ----- | ----- | ----- | 
| **AddressSanitizer (ASan)** | Detects buffer overflows, UAF, double-free, leaks | `gcc -fsanitize=address -g -O1 app.c -o app` | 
| **UBSan** | Detects signed overflow, null deref, bad shifts, alignment | `gcc -fsanitize=undefined -g -O1 app.c -o app` | 
| **ThreadSanitizer (TSan)** | Detects data races and deadlocks | `gcc -fsanitize=thread -g -O1 -pthread app.c -o app` | 
| **Valgrind** | Deep heap leak & uninitialized-read analysis (Linux) | `valgrind --leak-check=full --track-origins=yes ./app` | 
| **GDB** | Interactive debugger (breakpoints, backtraces, watchpoints) | `gdb ./app` (`break main`, `run`, `bt`, `p var`) | 
| **clang-tidy / cppcheck** | Static analysis before runtime | `cppcheck --enable=all src/` | 

## Module 15: Modern C (C11–C23) Quick Reference & Capstone Projects

### 15.1 Key C23 (ISO/IEC 9899:2024) Upgrades

When targeting `-std=c23` (GCC 14+, Clang 19+):

* **`nullptr`:** Type-safe null pointer constant of type `nullptr_t` (replaces ambiguous `NULL`).

* **`bool`, `true`, `false`, `static_assert`, `alignas`, `alignof`, `thread_local`:** Native keywords (no headers required).

* **`constexpr`:** True compile-time constants for objects (usable in array bounds and `case` labels).

* **`typeof` / `typeof_unqual`:** Deduce the type of an expression safely in generic macros.

* **`<stdckdint.h>`:** Overflow-checked arithmetic (`ckd_add`, `ckd_sub`, `ckd_mul`).

* **`<stdbit.h>`:** Portable bit utilities (`stdc_count_ones`, `stdc_leading_zeros`, `stdc_has_single_bit`).

* **`[[nodiscard]]`, `[[maybe_unused]]`, `[[fallthrough]]`, `[[deprecated]]`:** Standard attributes.

* **Empty initializer `{}`:** Universally zero-initializes any object (`Student s = {};`).

* **`enum` fixed underlying type:** `enum Status : uint8_t { OK = 0, ERR = 1 };`.

* **`#embed "file.bin"`:** Directly embed binary resources as integer byte lists at compile time.

### 15.2 Progressive Capstone Projects

Build these in order—compiling every project with `-std=c17 -Wall -Wextra -Wpedantic -fsanitize=address,undefined` and verifying **zero warnings and zero sanitizer errors**:

1. **Level 1 — Safe CLI Unit Converter & Statistics Tool**

   * *Skills:* `argc`/`argv`, `fgets` + `strtod`, floating-point precision, `qsort`, `errno`.

   * *Goal:* Read numbers from a file or `stdin`, compute min/max/mean/median/std-dev, and handle malformed lines gracefully.

2. **Level 2 — Generic Dynamic String & CSV Parser**

   * *Skills:* `malloc`/`realloc`/`free`, opaque `struct`, `goto cleanup`, file I/O, arena allocation.

   * *Goal:* Parse RFC 4180 CSV files (including quoted fields with commas) into an in-memory table with zero leaks under Valgrind/ASan.

3. **Level 3 — In-Memory Key-Value Store with Binary Persistence**

   * *Skills:* Hash table (FNV-1a + resizing), fixed-width binary serialization (`uint32_t`, endianness handling), `fread`/`fwrite`, `Makefile` multi-file layout.

   * *Goal:* Support `SET`, `GET`, `DEL`, `SAVE`, and `LOAD` commands with checksum verification.

4. **Level 4 — Multi-Threaded HTTP/1.1 Static File Server (or Custom Shell)**

   * *Skills:* Threads/mutexes (`<threads.h>` or `pthreads`), signals (`SIGINT` graceful shutdown), sockets (POSIX/Winsock) or `fork`/`exec`/`pipe`, strict bounds checking.

   * *Goal:* Serve concurrent requests safely while resisting path-traversal (`..`) and oversized header attacks.
