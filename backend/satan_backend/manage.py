#!/usr/bin/env python
import os
import sys
from pathlib import Path

def main():
    
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'satan_backend.settings')
    from django.core.management import execute_from_command_line
    if len(sys.argv) >= 2 and sys.argv[1] == 'test':
        has_label = any(arg and not arg.startswith('-') and not str(arg).isdigit() for arg in sys.argv[2:])
        if not has_label:
            sys.argv.append('collector')
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()
