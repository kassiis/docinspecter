import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog
from tkinter.scrolledtext import ScrolledText

from scanner import scan, worker


def main():
    root = tk.Tk()
    root.title('DocInspecter  |  PDF inspection')
    root.geometry('830x600')
    root.minsize(690, 480)
    navy, ink, mint = '#112e38', '#203943', '#8af1c5'
    root.configure(bg='#eff4f4')
    root.option_add('*Font', '{Segoe UI} 11')
    pool = ThreadPoolExecutor(max_workers=1)
    header = tk.Frame(root, bg=navy, padx=26, pady=20)
    header.pack(fill='x')

    def display(message):
        title, _, details = message.partition('\n\n')
        status.configure(text=title)
        body.configure(state='normal')
        body.delete('1.0', 'end')
        for line in details.splitlines():
            tag = 'sample' if line.startswith('    ') else 'normal'
            if ' · High ' in line:
                tag = 'high'
            elif ' · Review ' in line or ' · Partial ' in line:
                tag = 'review'
            body.insert('end', line + '\n', tag)
        body.configure(state='disabled')

    def choose(event=None):
        if button['state'] == 'disabled':
            return
        path = filedialog.askopenfilename(filetypes=[('PDF document', '*.pdf')])
        if path:
            inspect(path)

    def inspect(path):
        button.configure(state='disabled')
        name.configure(text=Path(path).name)
        display('Inspecting document…')
        future = pool.submit(scan, path)

        def poll():
            if not future.done():
                root.after(100, poll)
                return
            button.configure(state='normal')
            display('Unscannable — scanner failed' if future.exception() else future.result())
        poll()

    button = tk.Button(header, text='Choose PDF…', command=choose, bg=mint,
                       fg=navy, font=('Segoe UI', 11, 'bold'), relief='flat',
                       cursor='hand2', padx=18, pady=9)
    button.pack(side='right')
    tk.Label(header, text='DocInspecter', font=('Segoe UI', 21, 'bold'),
             fg='white', bg=navy).pack(anchor='w')
    tk.Label(header, text='OFFLINE   /   WINDOWS    •    0.2.0 BETA',
             font=('Segoe UI', 9, 'bold'), fg=mint, bg=navy).pack(anchor='w')
    name = tk.Label(root, text='Local PDFs    /    20 MiB maximum    /    Up to 100 pages',
                    fg='#43646d', bg=root['bg'], anchor='w')
    name.pack(fill='x', padx=26, pady=12)
    tk.Label(root, text='Treat quoted text as untrusted. A scan cannot guarantee safety. '
             'No OCR.\nBeta build • Use trusted test files only. The parser is not sandboxed.',
             justify='left', fg=ink, bg=root['bg'], font=('Segoe UI', 10)).pack(
                 side='bottom', anchor='w', padx=26, pady=15)
    status = tk.Label(root, font=('Segoe UI', 14, 'bold'), fg=navy, bg='white',
                      anchor='w', padx=18, pady=14, wraplength=610, justify='left')
    status.pack(fill='x', padx=26)
    body = ScrolledText(root, wrap='word', padx=18, pady=6, relief='flat',
                        fg=ink, bg='white', spacing2=4, height=4)
    body.pack(fill='both', expand=True, padx=26)
    body.tag_configure('high', foreground='#a42137', font=('Segoe UI', 11, 'bold'))
    body.tag_configure('review', foreground='#874808', font=('Segoe UI', 11, 'bold'))
    body.tag_configure('sample', foreground='#466471')
    display('Inspect a PDF on this computer\n\nChoose a file or press Ctrl+O. The original stays unchanged.'
            '\n\nChecks include low-visibility text, instruction-like phrases, actions and attachments.'
            '\n\nHigh     Hidden or low-visibility text matches an instruction pattern.'
            '\nReview     Check the evidence in context. Normal documents can trigger these clues.'
            '\nPartial     Some content could not be checked.')
    root.bind('<Control-o>', choose)
    if len(sys.argv) == 2 and sys.argv[1].lower().endswith('.pdf'):
        root.after(100, inspect, sys.argv[1])
    root.mainloop()
    pool.shutdown(wait=False)


if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        worker()
    else:
        main()
