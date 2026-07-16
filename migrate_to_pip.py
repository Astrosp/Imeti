import os
import shutil
import re
import subprocess

def run_command(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Command failed: {result.stderr}")
    else:
        print(result.stdout)

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    target_dir = os.path.join(root_dir, 'imate')

    # 1. Create a new git branch
    print("--- 1. Git Operations ---")
    run_command("git checkout -b feature/pip-packaging")

    # 2. Create target directory
    print("\n--- 2. Creating Package Structure ---")
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)
        print(f"Created {target_dir}")

    # 3. Move files and directories
    print("\n--- 3. Moving Files ---")
    items_to_move = ['core', 'gui', 'models', 'assets', 'main.py']
    for item in items_to_move:
        src = os.path.join(root_dir, item)
        dst = os.path.join(target_dir, item)
        if os.path.exists(src):
            shutil.move(src, dst)
            print(f"Moved {item} to {target_dir}")
        else:
            print(f"Skipped {item} (not found)")

    # 4. Create __init__.py files
    print("\n--- 4. Creating Setup Files ---")
    init_path = os.path.join(target_dir, '__init__.py')
    if not os.path.exists(init_path):
        with open(init_path, 'w') as f:
            f.write("# Imate Application Package\n")
        print("Created imate/__init__.py")

    # 5. Create setup.py
    setup_py_content = """from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as f:
    requirements = f.read().splitlines()

setup(
    name="imate",
    version="1.0.0",
    author="Your Name",
    description="Cyberpunk-Themed Local Image Privacy Tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    include_package_data=True,
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "imate=imate.main:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: Other/Proprietary License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.10",
)
"""
    setup_path = os.path.join(root_dir, 'setup.py')
    with open(setup_path, 'w') as f:
        f.write(setup_py_content)
    print("Created setup.py")
    
    # Check if main.py has def main():
    main_path = os.path.join(target_dir, 'main.py')
    if os.path.exists(main_path):
        with open(main_path, 'r', encoding='utf-8') as f:
            main_code = f.read()
        if "def main():" not in main_code:
            print("Wrapping main.py logic in def main()...")
            lines = main_code.splitlines()
            new_code = []
            has_def_main = False
            for line in lines:
                if line.strip() == "app = ImateApp()" or line.strip() == "app.mainloop()":
                    if not has_def_main:
                        new_code.append("def main():")
                        has_def_main = True
                    new_code.append("    " + line)
                else:
                    new_code.append(line)
            if has_def_main:
                new_code.append("\nif __name__ == '__main__':\n    main()")
                with open(main_path, 'w', encoding='utf-8') as f:
                    f.write("\n".join(new_code))

    # 6. Refactor imports
    print("\n--- 5. Refactoring Imports ---")
    import_patterns = [
        (re.compile(r'^(\s*)from\s+core(\s|\.)'), r'\1from imate.core\2'),
        (re.compile(r'^(\s*)from\s+gui(\s|\.)'), r'\1from imate.gui\2'),
        (re.compile(r'^(\s*)import\s+core(\s|$)'), r'\1import imate.core\2'),
        (re.compile(r'^(\s*)import\s+gui(\s|$)'), r'\1import imate.gui\2'),
    ]

    for root, dirs, files in os.walk(target_dir):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                new_content = content
                for pattern, replacement in import_patterns:
                    # Multi-line matching is not needed since we match line by line
                    lines = new_content.splitlines()
                    updated_lines = []
                    for line in lines:
                        new_line = pattern.sub(replacement, line)
                        updated_lines.append(new_line)
                    new_content = "\n".join(updated_lines)

                if new_content != content:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    print(f"Updated imports in {os.path.relpath(filepath, root_dir)}")

    print("\n--- Migration Complete! ---")
    print("You can now test the package by running: pip install -e .")
    print("And then type 'imate' to start the app.")

if __name__ == '__main__':
    main()
