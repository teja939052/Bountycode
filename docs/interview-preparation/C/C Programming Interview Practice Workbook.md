# C Programming Interview Practice Workbook

30 supplied exercises with complete C solutions, sample runs, and explanations. Try each problem before reading the solution.

Compile single-file examples separately with gcc -std=c17 -Wall -Wextra -Wpedantic program.c -o program. Use valid input of the requested type. Practice 30 includes its own multi-file build command.

## A. Beginner coding practice

### 1. Print a welcome message and student details

**Answer**

```c
#include <stdio.h>

int main(void) {
    printf("Welcome to BountyCode!\n");
    printf("Name: Jagadish\n");
    printf("Course: C Programming\n");

    return 0;
}
```

**Sample run**

```text
Output:

Welcome to BountyCode!
Name: Jagadish
Course: C Programming
```

> **Explanation**
>
> The printf() function displays text on the screen. The \n moves the cursor to a new line.

### 2. Check whether a number is even or odd

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n;

    printf("Enter a number: ");
    scanf("%d", &n);

    if (n % 2 == 0) {
        printf("Even number");
    } else {
        printf("Odd number");
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a number: 8
Even number
```

> **Explanation**
>
> If a number is divisible by 2, its remainder is zero, so it is even.

### 3. Find the largest of three numbers

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a, b, c;

    printf("Enter three numbers: ");
    scanf("%d %d %d", &a, &b, &c);

    if (a >= b && a >= c) {
        printf("Largest = %d", a);
    } else if (b >= a && b >= c) {
        printf("Largest = %d", b);
    } else {
        printf("Largest = %d", c);
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter three numbers: 10 25 15
Largest = 25
```

> **Explanation**
>
> Compare each number with the other two. The number greater than or equal to both is the largest.

### 4. Calculate factorial using a loop

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n;
    unsigned long long fact = 1;

    printf("Enter a number: ");
    scanf("%d", &n);

    if (n < 0 || n > 20) {
        printf("Enter a number between 0 and 20");
    } else {
        for (int i = 1; i <= n; i++) {
            fact = fact * i;
        }

        printf("Factorial = %llu", fact);
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a number: 5
Factorial = 120
```

> **Explanation**
>
> Factorial is the product of all positive integers up to the given number. The factorial of 0 is 1.

### 5. Print the first n Fibonacci terms

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n, a = 0, b = 1, next;

    printf("Enter number of terms: ");
    scanf("%d", &n);

    if (n <= 0) {
        printf("Enter a positive number");
    } else {
        for (int i = 1; i <= n; i++) {
            printf("%d ", a);

            next = a + b;
            a = b;
            b = next;
        }
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter number of terms: 7
0 1 1 2 3 5 8
```

> **Explanation**
>
> Each new term is calculated by adding the previous two terms.

**Practice note**  
Use a small term count. This version uses int and calculates the next term after every print. On a 32-bit int, limit the input to 45 terms to avoid signed overflow.

### 6. Check whether a year is a leap year

**Answer**

```c
#include <stdio.h>

int main(void) {
    int year;

    printf("Enter year: ");
    scanf("%d", &year);

    if (year > 0 &&
        (year % 400 == 0 ||
        (year % 4 == 0 && year % 100 != 0))) {
        printf("Leap year");
    } else {
        printf("Not a leap year");
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter year: 2024
Leap year
```

> **Explanation**
>
> A year is a leap year if it is divisible by 400, or divisible by 4 but not by 100.

### 7. Reverse an integer and check whether it is a palindrome

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n, original, remainder;
    long long reverse = 0;

    printf("Enter a non-negative number: ");
    scanf("%d", &n);

    if (n < 0) {
        printf("Enter a non-negative number");
        return 0;
    }

    original = n;

    while (n > 0) {
        remainder = n % 10;
        reverse = reverse * 10 + remainder;
        n = n / 10;
    }

    printf("Reverse = %lld\n", reverse);

    if (original == reverse) {
        printf("Palindrome");
    } else {
        printf("Not a palindrome");
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a non-negative number: 121
Reverse = 121
Palindrome
```

> **Explanation**
>
> Extract the last digit using % 10, append it to the reversed number, and remove the last digit using / 10.

**Practice note**  
Use a nonnegative int whose reversed digits fit in long long. Leading zeros in the reversed value are dropped.

### 8. Find the sum of digits

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n, digit, sum = 0;

    printf("Enter a number: ");
    scanf("%d", &n);

    if (n < 0) {
        n = -n;
    }

    while (n > 0) {
        digit = n % 10;
        sum = sum + digit;
        n = n / 10;
    }

    printf("Sum of digits = %d", sum);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a number: 1234
Sum of digits = 10
```

> **Explanation**
>
> Extract each digit and add it to sum. This also produces zero for input zero.

**Practice note**  
Use an int other than INT_MIN. Negating INT_MIN can overflow on typical implementations.

### 9. Generate a multiplication table

**Answer**

```c
#include <stdio.h>

int main(void) {
    int n;

    printf("Enter a number: ");
    scanf("%d", &n);

    for (int i = 1; i <= 10; i++) {
        printf("%d x %d = %d\n", n, i, n * i);
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a number: 5
5 x 1 = 5
5 x 2 = 10
5 x 3 = 15
...
5 x 10 = 50
```

> **Explanation**
>
> The loop runs from 1 to 10 and multiplies the input number by each value.

**Practice note**  
Use a number whose products through ten stay within the int range.

### 10. Convert temperatures

**Answer**

```c
#include <stdio.h>

int main(void) {
    float celsius, fahrenheit;

    printf("Enter temperature in Celsius: ");
    scanf("%f", &celsius);

    fahrenheit = (celsius * 9 / 5) + 32;

    printf("Fahrenheit = %.2f", fahrenheit);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter temperature in Celsius: 25
Fahrenheit = 77.00
```

> **Explanation**
>
> The conversion formula is:
>
> F
> =
> 9
> 5
> C
> +
> 32
> F= 
> 5
> 9
> ​
>  C+32

## B. Intermediate coding practice

### 11. Print all prime numbers in a range

**Answer**

```c
#include <stdio.h>

int main(void) {
    int start, end, prime;

    printf("Enter range: ");
    scanf("%d %d", &start, &end);

    for (int n = start; n <= end; n++) {
        if (n < 2) continue;

        prime = 1;

        for (int i = 2; i <= n / i; i++) {
            if (n % i == 0) {
                prime = 0;
                break;
            }
        }

        if (prime) {
            printf("%d ", n);
        }
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter range: 1 20
2 3 5 7 11 13 17 19
```

> **Explanation**
>
> A prime number has exactly two positive factors: 1 and itself. We check divisibility up to the square root of the number.

**Practice note**  
Use a moderate range. An overflow-resistant divisor bound is i <= n / i when n is positive.

### 12. Find GCD and LCM

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a, b, x, y, temp, gcd, lcm;

    printf("Enter two numbers: ");
    scanf("%d %d", &a, &b);

    if (a <= 0 || b <= 0) {
        printf("Enter positive numbers");
        return 0;
    }

    x = a;
    y = b;

    while (y != 0) {
        temp = y;
        y = x % y;
        x = temp;
    }

    gcd = x;
    lcm = (a / gcd) * b;

    printf("GCD = %d\n", gcd);
    printf("LCM = %d", lcm);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter two numbers: 12 18
GCD = 6
LCM = 36
```

> **Explanation**
>
> The Euclidean algorithm repeatedly replaces the two numbers with the divisor and remainder. LCM is calculated using:
>
> L
> C
> M
> =
> a
> ×
> b
> G
> C
> D
> LCM= 
> GCD
> a×b
> ​
>
> For very large inputs, use a wider integer type and check for overflow.

**Practice note**  
Use positive integers whose LCM fits in int. Dividing by the GCD first reduces the intermediate product.

### 13. Implement linear search and binary search

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[100], n, key;
    int linear = -1, binary = -1;
    int low, high, mid;

    printf("Enter array size: ");
    scanf("%d", &n);

    if (n < 1 || n > 100) return 0;

    printf("Enter sorted elements: ");
    for (int i = 0; i < n; i++) {
        scanf("%d", &a[i]);
    }

    printf("Enter search value: ");
    scanf("%d", &key);

    /* Linear search */
    for (int i = 0; i < n; i++) {
        if (a[i] == key) {
            linear = i;
            break;
        }
    }

    /* Binary search */
    low = 0;
    high = n - 1;

    while (low <= high) {
        mid = low + (high - low) / 2;

        if (a[mid] == key) {
            binary = mid;
            break;
        } else if (a[mid] < key) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }

    printf("Linear search index = %d\n", linear);
    printf("Binary search index = %d\n", binary);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter array size: 5
Enter sorted elements: 10 20 30 40 50
Enter search value: 30
Linear search index = 2
Binary search index = 2
```

> **Explanation**
>
> Linear search checks elements one by one.
>
> Binary search repeatedly divides the search range into halves.
>
> Binary search requires sorted input.

**Practice note**  
Binary search requires ascending order. An index in the output is zero-based.

### 14. Sort an array using bubble sort and selection sort

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[100], b[100], n, temp, min;

    printf("Enter array size: ");
    scanf("%d", &n);

    if (n < 1 || n > 100) return 0;

    printf("Enter elements: ");
    for (int i = 0; i < n; i++) {
        scanf("%d", &a[i]);
        b[i] = a[i];
    }

    /* Bubble sort */
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - i - 1; j++) {
            if (a[j] > a[j + 1]) {
                temp = a[j];
                a[j] = a[j + 1];
                a[j + 1] = temp;
            }
        }
    }

    printf("Bubble sort: ");
    for (int i = 0; i < n; i++)
        printf("%d ", a[i]);

    /* Selection sort */
    for (int i = 0; i < n - 1; i++) {
        min = i;

        for (int j = i + 1; j < n; j++) {
            if (b[j] < b[min])
                min = j;
        }

        temp = b[i];
        b[i] = b[min];
        b[min] = temp;
    }

    printf("\nSelection sort: ");
    for (int i = 0; i < n; i++)
        printf("%d ", b[i]);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter array size: 5
Enter elements: 5 2 8 1 3
Bubble sort: 1 2 3 5 8
Selection sort: 1 2 3 5 8
```

> **Explanation**
>
> Bubble sort swaps adjacent elements when they are in the wrong order.
>
> Selection sort finds the smallest remaining element and places it in the correct position.

### 15. Merge two sorted arrays

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[50], b[50], c[100];
    int n, m, i = 0, j = 0, k = 0;

    printf("Enter first array size: ");
    scanf("%d", &n);

    if (n < 1 || n > 50) return 0;

    printf("Enter sorted first array: ");
    for (int x = 0; x < n; x++)
        scanf("%d", &a[x]);

    printf("Enter second array size: ");
    scanf("%d", &m);

    if (m < 1 || m > 50) return 0;

    printf("Enter sorted second array: ");
    for (int x = 0; x < m; x++)
        scanf("%d", &b[x]);

    while (i < n && j < m) {
        if (a[i] < b[j])
            c[k++] = a[i++];
        else
            c[k++] = b[j++];
    }

    while (i < n)
        c[k++] = a[i++];

    while (j < m)
        c[k++] = b[j++];

    printf("Merged array: ");
    for (int x = 0; x < k; x++)
        printf("%d ", c[x]);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter first array size: 3
Enter sorted first array: 1 4 7
Enter second array size: 3
Enter sorted second array: 2 5 8
Merged array: 1 2 4 5 7 8
```

> **Explanation**
>
> Compare the current elements of both arrays and copy the smaller one into the third array. Finally, copy any remaining elements.

### 16. Find the second-largest distinct element

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[100], n;
    int largest, second;
    int found = 0;

    printf("Enter array size: ");
    scanf("%d", &n);

    if (n < 2 || n > 100) return 0;

    printf("Enter elements: ");
    for (int i = 0; i < n; i++)
        scanf("%d", &a[i]);

    largest = a[0];

    for (int i = 1; i < n; i++) {
        if (a[i] > largest)
            largest = a[i];
    }

    for (int i = 0; i < n; i++) {
        if (a[i] < largest) {
            if (!found || a[i] > second) {
                second = a[i];
                found = 1;
            }
        }
    }

    if (found)
        printf("Second largest = %d", second);
    else
        printf("No second distinct largest element");

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter array size: 5
Enter elements: 10 30 20 30 15
Second largest = 20
```

> **Explanation**
>
> First find the largest value. Then find the greatest value strictly smaller than it.

### 17. Count word frequency in a line of text

**Answer**

```c
#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char line[500];
    char words[100][50];
    int count[100] = {0};
    int total = 0;

    printf("Enter a sentence: ");
    fgets(line, sizeof(line), stdin);

    char *token = strtok(line, " \t\n");

    while (token != NULL && total < 100) {
        for (int i = 0; token[i]; i++)
            token[i] = (char)tolower((unsigned char)token[i]);

        int found = 0;

        for (int i = 0; i < total; i++) {
            if (strcmp(words[i], token) == 0) {
                count[i]++;
                found = 1;
                break;
            }
        }

        if (!found && strlen(token) < 50) {
            strcpy(words[total], token);
            count[total] = 1;
            total++;
        }

        token = strtok(NULL, " \t\n");
    }

    printf("\nWord frequencies:\n");

    for (int i = 0; i < total; i++)
        printf("%s : %d\n", words[i], count[i]);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a sentence: C is easy and C is useful

Word frequencies:
c : 2
is : 2
easy : 1
and : 1
useful : 1
```

> **Explanation**
>
> strtok() separates the sentence into words. strcmp() checks whether a word already exists. The corresponding counter is increased when it does.
>
> This simple version treats punctuation as part of a word.

**Practice note**  
Use a line that fits the buffer and tokens shorter than 50 bytes.

### 18. Check whether two strings are anagrams

**Answer**

```c
#include <stdio.h>
#include <string.h>
#include <ctype.h>

int main(void) {
    char a[100], b[100];
    int count[256] = {0};
    int valid = 1;

    printf("Enter first string: ");
    fgets(a, sizeof(a), stdin);

    printf("Enter second string: ");
    fgets(b, sizeof(b), stdin);

    for (int i = 0; a[i]; i++) {
        if (a[i] != '\n' && !isspace((unsigned char)a[i]))
            count[(unsigned char)tolower((unsigned char)a[i])]++;
    }

    for (int i = 0; b[i]; i++) {
        if (b[i] != '\n' && !isspace((unsigned char)b[i]))
            count[(unsigned char)tolower((unsigned char)b[i])]--;
    }

    for (int i = 0; i < 256; i++) {
        if (count[i] != 0) {
            valid = 0;
            break;
        }
    }

    if (valid)
        printf("Anagrams");
    else
        printf("Not anagrams");

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter first string: listen
Enter second string: silent
Anagrams
```

> **Explanation**
>
> Each character increases its frequency in the first string and decreases its frequency in the second. If all final counts are zero, the strings are anagrams.

**Practice note**  
Use ordinary single-byte text for the byte-frequency demonstration.

### 19. Matrix addition and multiplication

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[10][10], b[10][10], sum[10][10];
    int product[10][10] = {0};
    int r1, c1, r2, c2;

    printf("Enter rows and columns of first matrix: ");
    scanf("%d %d", &r1, &c1);

    printf("Enter rows and columns of second matrix: ");
    scanf("%d %d", &r2, &c2);

    if (r1 < 1 || r1 > 10 || c1 < 1 || c1 > 10 ||
        r2 < 1 || r2 > 10 || c2 < 1 || c2 > 10) {
        printf("Invalid dimensions");
        return 0;
    }

    printf("Enter first matrix:\n");
    for (int i = 0; i < r1; i++)
        for (int j = 0; j < c1; j++)
            scanf("%d", &a[i][j]);

    printf("Enter second matrix:\n");
    for (int i = 0; i < r2; i++)
        for (int j = 0; j < c2; j++)
            scanf("%d", &b[i][j]);

    if (r1 == r2 && c1 == c2) {
        printf("Addition:\n");

        for (int i = 0; i < r1; i++) {
            for (int j = 0; j < c1; j++) {
                sum[i][j] = a[i][j] + b[i][j];
                printf("%d ", sum[i][j]);
            }
            printf("\n");
        }
    } else {
        printf("Addition not possible\n");
    }

    if (c1 == r2) {
        printf("Multiplication:\n");

        for (int i = 0; i < r1; i++) {
            for (int j = 0; j < c2; j++) {
                for (int k = 0; k < c1; k++) {
                    product[i][j] += a[i][k] * b[k][j];
                }
                printf("%d ", product[i][j]);
            }
            printf("\n");
        }
    } else {
        printf("Multiplication not possible\n");
    }

    return 0;
}
```

**Sample run**

```text
Sample input:

First matrix:
1 2
3 4

Second matrix:
5 6
7 8
Expected output:

Addition:
6 8
10 12

Multiplication:
19 22
43 50
```

> **Explanation**
>
> Matrix addition adds corresponding elements. Matrix multiplication multiplies rows of the first matrix by columns of the second matrix and adds the products.

**Practice note**  
Use small matrix entries so the products and accumulated sums fit in int.

### 20. Transpose a matrix and check whether it is symmetric

**Answer**

```c
#include <stdio.h>

int main(void) {
    int a[10][10], transpose[10][10];
    int r, c, symmetric = 1;

    printf("Enter rows and columns: ");
    scanf("%d %d", &r, &c);

    if (r < 1 || r > 10 || c < 1 || c > 10)
        return 0;

    printf("Enter matrix elements:\n");

    for (int i = 0; i < r; i++) {
        for (int j = 0; j < c; j++) {
            scanf("%d", &a[i][j]);
            transpose[j][i] = a[i][j];
        }
    }

    printf("Transpose:\n");

    for (int i = 0; i < c; i++) {
        for (int j = 0; j < r; j++)
            printf("%d ", transpose[i][j]);

        printf("\n");
    }

    if (r == c) {
        for (int i = 0; i < r; i++) {
            for (int j = 0; j < c; j++) {
                if (a[i][j] != transpose[i][j])
                    symmetric = 0;
            }
        }

        if (symmetric)
            printf("Symmetric matrix");
        else
            printf("Not a symmetric matrix");
    } else {
        printf("Symmetry check requires a square matrix");
    }

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter rows and columns: 2 2
Enter matrix elements:
1 2
2 3

Transpose:
1 2
2 3
Symmetric matrix
```

> **Explanation**
>
> The transpose swaps rows and columns. A square matrix is symmetric if it is equal to its transpose.
>
> These programs introduce important data structures, dynamic memory, file operations, and modular programming concepts commonly tested in technical interviews.

## C. Advanced coding practice

### 21. Implement a singly linked list

Concepts: Structures, pointers, dynamic memory allocation.

**Answer**

```c
#include <stdio.h>
#include <stdlib.h>

struct Node {
    int data;
    struct Node *next;
};

struct Node *head = NULL;

void insert(int value) {
    struct Node *newNode = malloc(sizeof *newNode);

    if (newNode == NULL) {
        printf("Memory allocation failed\n");
        return;
    }

    newNode->data = value;
    newNode->next = NULL;

    if (head == NULL) {
        head = newNode;
    } else {
        struct Node *temp = head;

        while (temp->next != NULL)
            temp = temp->next;

        temp->next = newNode;
    }
}

void display(void) {
    struct Node *temp = head;

    while (temp != NULL) {
        printf("%d -> ", temp->data);
        temp = temp->next;
    }

    printf("NULL\n");
}

void search(int key) {
    struct Node *temp = head;

    while (temp != NULL) {
        if (temp->data == key) {
            printf("Element found\n");
            return;
        }

        temp = temp->next;
    }

    printf("Element not found\n");
}

void deleteNode(int key) {
    struct Node *temp = head;
    struct Node *previous = NULL;

    while (temp != NULL && temp->data != key) {
        previous = temp;
        temp = temp->next;
    }

    if (temp == NULL) {
        printf("Element not found\n");
        return;
    }

    if (previous == NULL)
        head = temp->next;
    else
        previous->next = temp->next;

    free(temp);
}

void cleanup(void) {
    while (head != NULL) {
        struct Node *temp = head;
        head = head->next;
        free(temp);
    }
}

int main(void) {
    insert(10);
    insert(20);
    insert(30);

    printf("Linked list: ");
    display();

    search(20);

    deleteNode(20);

    printf("After deletion: ");
    display();

    cleanup();

    return 0;
}
```

**Sample run**

```text
Output:

Linked list: 10 -> 20 -> 30 -> NULL
Element found
After deletion: 10 -> 30 -> NULL
```

> **Explanation**
>
> Each node contains data and a pointer to the next node.
>
> insert() adds a new node at the end.
>
> search() checks whether a value exists.
>
> deleteNode() removes a node and releases its memory.
>
> cleanup() releases all remaining nodes.

### 22. Implement a stack using an array

Concepts: Arrays, LIFO, push, pop, peek.

**Answer**

```c
#include <stdio.h>

#define SIZE 5

int stack[SIZE];
int top = -1;

void push(int value) {
    if (top == SIZE - 1) {
        printf("Stack overflow\n");
        return;
    }

    stack[++top] = value;
}

void pop(void) {
    if (top == -1) {
        printf("Stack underflow\n");
        return;
    }

    printf("Removed: %d\n", stack[top--]);
}

void peek(void) {
    if (top == -1) {
        printf("Stack is empty\n");
    } else {
        printf("Top element: %d\n", stack[top]);
    }
}

void display(void) {
    if (top == -1) {
        printf("Stack is empty\n");
        return;
    }

    for (int i = top; i >= 0; i--)
        printf("%d ", stack[i]);

    printf("\n");
}

int main(void) {
    push(10);
    push(20);
    push(30);

    printf("Stack: ");
    display();

    peek();
    pop();

    printf("After pop: ");
    display();

    return 0;
}
```

**Sample run**

```text
Output:

Stack: 30 20 10
Top element: 30
Removed: 30
After pop: 20 10
```

> **Explanation**
>
> A stack follows LIFO (Last In, First Out). The last inserted element is removed first.

### 23. Implement a queue

Concepts: Arrays, FIFO, enqueue, dequeue.

**Answer**

```c
#include <stdio.h>

#define SIZE 5

int queue[SIZE];
int front = 0;
int rear = -1;
int count = 0;

void enqueue(int value) {
    if (count == SIZE) {
        printf("Queue is full\n");
        return;
    }

    rear = (rear + 1) % SIZE;
    queue[rear] = value;
    count++;
}

void dequeue(void) {
    if (count == 0) {
        printf("Queue is empty\n");
        return;
    }

    printf("Removed: %d\n", queue[front]);

    front = (front + 1) % SIZE;
    count--;
}

void display(void) {
    if (count == 0) {
        printf("Queue is empty\n");
        return;
    }

    for (int i = 0; i < count; i++)
        printf("%d ", queue[(front + i) % SIZE]);

    printf("\n");
}

int main(void) {
    enqueue(10);
    enqueue(20);
    enqueue(30);

    printf("Queue: ");
    display();

    dequeue();

    printf("After deletion: ");
    display();

    return 0;
}
```

**Sample run**

```text
Output:

Queue: 10 20 30
Removed: 10
After deletion: 20 30
```

> **Explanation**
>
> A queue follows FIFO (First In, First Out). The first inserted element is removed first. This implementation uses a circular array to reuse available positions.

### 24. Store student records using structures and files

Concepts: Structures, arrays, file handling, fwrite and fread.

**Answer**

```c
#include <stdio.h>

struct Student {
    int roll;
    char name[50];
    float marks;
};

int main(void) {
    struct Student s;
    FILE *fp;

    fp = fopen("students.dat", "wb");

    if (fp == NULL) {
        printf("Unable to open file");
        return 1;
    }

    printf("Enter roll number: ");
    scanf("%d", &s.roll);

    printf("Enter name: ");
    scanf(" %49[^\n]", s.name);

    printf("Enter marks: ");
    scanf("%f", &s.marks);

    if (fwrite(&s, sizeof s, 1, fp) != 1) {
        printf("File write failed");
        fclose(fp);
        return 1;
    }

    fclose(fp);

    fp = fopen("students.dat", "rb");

    if (fp == NULL) {
        printf("Unable to read file");
        return 1;
    }

    if (fread(&s, sizeof s, 1, fp) == 1) {
        printf("\nStudent Details\n");
        printf("Roll: %d\n", s.roll);
        printf("Name: %s\n", s.name);
        printf("Marks: %.2f\n", s.marks);
    } else {
        printf("File read failed");
    }

    fclose(fp);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter roll number: 101
Enter name: Rahul
Enter marks: 85.5

Student Details
Roll: 101
Name: Rahul
Marks: 85.50
```

> **Explanation**
>
> The structure groups student details. fwrite() stores the record in a binary file, and fread() retrieves it.
>
> Note: This example is intended for reading and writing records using the same program and compatible environment. Raw structure files are not a portable interchange format across different systems or compiler layouts.

**Practice note**  
Run in a scratch folder. The binary records are intended for the same program and a compatible build environment.

### 25. Create a dynamically resized array

Concepts: malloc, realloc, free.

**Answer**

```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int n, newSize;
    int *arr;

    printf("Enter initial size: ");
    scanf("%d", &n);

    if (n <= 0) return 0;

    arr = malloc((size_t)n * sizeof *arr);

    if (arr == NULL) {
        printf("Memory allocation failed");
        return 1;
    }

    printf("Enter elements: ");

    for (int i = 0; i < n; i++)
        scanf("%d", &arr[i]);

    printf("Enter new size: ");
    scanf("%d", &newSize);

    if (newSize <= 0) {
        free(arr);
        return 0;
    }

    int *temp = realloc(
        arr,
        (size_t)newSize * sizeof *arr
    );

    if (temp == NULL) {
        printf("Resize failed");
        free(arr);
        return 1;
    }

    arr = temp;

    if (newSize > n) {
        printf("Enter additional elements: ");

        for (int i = n; i < newSize; i++)
            scanf("%d", &arr[i]);
    }

    printf("Updated array: ");

    for (int i = 0; i < newSize; i++)
        printf("%d ", arr[i]);

    free(arr);

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter initial size: 3
Enter elements: 10 20 30
Enter new size: 5
Enter additional elements: 40 50
Updated array: 10 20 30 40 50
```

> **Explanation**
>
> malloc() creates the original array. realloc() changes its allocated size. A temporary pointer protects the original allocation if resizing fails.

**Practice note**  
Use element counts small enough that the allocation size is representable as size_t.

### 26. Count words and lines in a text file

Concepts: File handling, fgets, character processing.

**Answer**

```c
#include <stdio.h>
#include <ctype.h>

int main(void) {
    FILE *fp;
    char filename[100];
    char line[500];

    int lines = 0;
    int words = 0;
    int inWord = 0;

    printf("Enter filename: ");
    scanf("%99s", filename);

    fp = fopen(filename, "r");

    if (fp == NULL) {
        printf("File not found");
        return 1;
    }

    while (fgets(line, sizeof line, fp) != NULL) {
        for (int i = 0; line[i] != '\0'; i++) {
            if (line[i] == '\n')
                lines++;

            if (isspace((unsigned char)line[i])) {
                inWord = 0;
            } else if (!inWord) {
                words++;
                inWord = 1;
            }
        }
    }

    if (ferror(fp)) {
        printf("Error reading file");
        fclose(fp);
        return 1;
    }

    fclose(fp);

    printf("Lines = %d\n", lines);
    printf("Words = %d\n", words);

    return 0;
}
```

**Sample run**

```text
Sample output:

Suppose notes.txt contains:

C programming is easy
Learn C programming
Output:

Lines = 2
Words = 7
```

> **Explanation**
>
> fgets() reads the file line by line. isspace() identifies whitespace, allowing the program to identify word boundaries.
>
> This simple version counts newline-terminated lines; a final non-empty line without a newline needs an additional line-count check in a production version.

**Practice note**  
Use the line-ending convention described below when comparing output.

### 27. Build a menu-driven contact book

Concepts: Structures, arrays, menu-driven programs, file persistence.

**Answer**

```c
#include <stdio.h>
#include <string.h>

#define MAX 100

struct Contact {
    char name[50];
    char phone[20];
};

int main(void) {
    struct Contact contacts[MAX];
    int count = 0;
    int choice;

    FILE *fp = fopen("contacts.txt", "a+");

    if (fp == NULL) {
        printf("Unable to open file");
        return 1;
    }

    while (count < MAX &&
           fscanf(fp, " %49[^|]|%19[^\n]\n",
                  contacts[count].name,
                  contacts[count].phone) == 2) {
        count++;
    }

    fclose(fp);

    do {
        printf("\n1. Add Contact\n");
        printf("2. Display Contacts\n");
        printf("3. Exit\n");
        printf("Enter choice: ");

        if (scanf("%d", &choice) != 1)
            break;

        if (choice == 1) {
            if (count == MAX) {
                printf("Contact book is full\n");
                continue;
            }

            printf("Enter name: ");
            scanf(" %49[^\n]", contacts[count].name);

            printf("Enter phone: ");
            scanf(" %19[^\n]", contacts[count].phone);

            fp = fopen("contacts.txt", "a");

            if (fp == NULL) {
                printf("File error\n");
                break;
            }

            if (fprintf(fp, "%s|%s\n",
                        contacts[count].name,
                        contacts[count].phone) < 0) {
                printf("Write failed\n");
                fclose(fp);
                break;
            }

            fclose(fp);

            count++;
            printf("Contact saved\n");

        } else if (choice == 2) {
            printf("\nContact List\n");

            for (int i = 0; i < count; i++) {
                printf("%s - %s\n",
                       contacts[i].name,
                       contacts[i].phone);
            }

        } else if (choice != 3) {
            printf("Invalid choice\n");
        }

    } while (choice != 3);

    return 0;
}
```

**Sample run**

```text
Sample output:

1. Add Contact
2. Display Contacts
3. Exit

Enter choice: 1
Enter name: Rahul
Enter phone: 9876543210
Contact saved
```

> **Explanation**
>
> Contact details are stored in a structure and appended to a text file. When the program starts, it reads the existing contacts.
>
> This is a basic learning example. It assumes contact names do not contain the | delimiter and does not implement editing or deletion.

**Practice note**  
Run in a scratch folder so saved contacts remain separate from any existing data.

### 28. Implement bit manipulation operations

Concepts: Bitwise AND, OR, XOR, NOT, shifting.

**Answer**

```c
#include <stdio.h>
#include <limits.h>

int main(void) {
    unsigned int n;
    unsigned int result;
    int position;
    unsigned int value_bits = 0;

    for (unsigned int bits = UINT_MAX; bits != 0; bits >>= 1)
        ++value_bits;

    printf("Enter a number: ");
    scanf("%u", &n);

    printf("Enter bit position: ");
    scanf("%d", &position);

    if (position < 0 ||
        (unsigned int)position >= value_bits) {
        printf("Invalid bit position");
        return 0;
    }

    /* Set bit */
    result = n | (1u << position);
    printf("After setting bit: %u\n", result);

    /* Clear bit */
    result = n & ~(1u << position);
    printf("After clearing bit: %u\n", result);

    /* Toggle bit */
    result = n ^ (1u << position);
    printf("After toggling bit: %u\n", result);

    /* Test bit */
    if (n & (1u << position))
        printf("Bit is SET\n");
    else
        printf("Bit is CLEAR\n");

    return 0;
}
```

**Sample run**

```text
Sample output:

Enter a number: 10
Enter bit position: 1
After setting bit: 10
After clearing bit: 8
After toggling bit: 8
Bit is SET
```

> **Explanation**
>
> Set: OR with a bit mask.
>
> Clear: AND with the inverted bit mask.
>
> Toggle: XOR with a bit mask.
>
> Test: AND with a bit mask.
>
> Bit positions are counted from zero, starting at the least significant bit.

**Practice note**  
The example now computes the number of value bits from UINT_MAX, so the shift limit accounts for padding bits.

### 29. Parse and validate command-line arguments

Concepts: argc, argv, strtol, command-line input.

**Answer**

```c
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>

int main(int argc, char *argv[]) {
    char *end1;
    char *end2;
    long a, b;

    if (argc != 3) {
        printf("Usage: program number1 number2\n");
        return 1;
    }

    errno = 0;
    a = strtol(argv[1], &end1, 10);

    if (errno == ERANGE ||
        end1 == argv[1] || *end1 != '\0' ||
        a < INT_MIN || a > INT_MAX) {
        printf("Invalid first number");
        return 1;
    }

    errno = 0;
    b = strtol(argv[2], &end2, 10);

    if (errno == ERANGE ||
        end2 == argv[2] || *end2 != '\0' ||
        b < INT_MIN || b > INT_MAX) {
        printf("Invalid second number");
        return 1;
    }

    printf("Sum = %ld\n", a + b);

    return 0;
}
```

**Sample run**

```text
Run the program:

gcc main.c -o program
./program 10 20

Output:

Sum = 30
```

> **Explanation**
>
> argc tells how many arguments were supplied.
>
> argv contains the arguments as strings.
>
> strtol() converts strings to integers.
>
> Error checks prevent invalid input from being accepted.

**Practice note**  
Use inputs whose sum fits in long. On platforms where long and int are the same width, two valid int arguments can still exceed that range.

### 30. Split a C project into a header and multiple source files

Concepts: Modular programming, header files, function declarations, linking.

**Answer**

**calculator.h**

```c
#ifndef CALCULATOR_H
#define CALCULATOR_H

int add(int a, int b);
int subtract(int a, int b);
int multiply(int a, int b);

#endif
```

**calculator.c**

```c
#include "calculator.h"

int add(int a, int b) {
    return a + b;
}

int subtract(int a, int b) {
    return a - b;
}

int multiply(int a, int b) {
    return a * b;
}
```

**main.c**

```c
#include <stdio.h>
#include "calculator.h"

int main(void) {
    int a = 20;
    int b = 10;

    printf("Addition = %d\n", add(a, b));
    printf("Subtraction = %d\n", subtract(a, b));
    printf("Multiplication = %d\n", multiply(a, b));

    return 0;
}
```

**Sample run**

```text
Compile the project:

gcc -std=c17 -Wall -Wextra -Wpedantic main.c calculator.c -o calculator

Run:

./calculator

Output:

Addition = 30
Subtraction = 10
Multiplication = 200
```

> **Explanation**
>
> calculator.h contains function declarations.
>
> calculator.c contains function definitions.
>
> main.c calls the functions.
>
> The compiler and linker combine the source files into one executable.
>
> This approach makes larger projects easier to maintain and organize.
