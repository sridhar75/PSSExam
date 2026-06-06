import os
import re
import sys
import textwrap

try:
    import pick
    from pick import Picker
except ImportError:
    print("The 'pick' library is missing. Please run: pip install pick")
    sys.exit(1)

def get_terminal_width():
    try:
        return os.get_terminal_size().columns
    except OSError:
        return 80

def format_box_string(text_lines, title="", width=76, box_style="light"):
    """Returns a string representing a clean text box with word wrap."""
    if box_style == "double":
        top_l, top_r, bot_l, bot_r, horiz, vert = "╔", "╗", "╚", "╝", "═", "║"
    else:
        top_l, top_r, bot_l, bot_r, horiz, vert = "┌", "┐", "└", "┘", "─", "│"
        
    content_width = width - 4
    box_lines = []
    
    if title:
        header = f"{top_l}═ {title} "
        header += horiz * (width - len(header) - 1) + top_r
    else:
        header = top_l + (horiz * (width - 2)) + top_r
        
    box_lines.append(header)
    
    for line in text_lines:
        wrapped_sublines = textwrap.wrap(line, width=content_width, break_long_words=False, replace_whitespace=False)
        if not wrapped_sublines:
            box_lines.append(f"{vert} {' ' * content_width} {vert}")
        for subline in wrapped_sublines:
            padding = content_width - len(subline)
            box_lines.append(f"{vert} {subline}{' ' * padding} {vert}")
            
    box_lines.append(bot_l + (horiz * (width - 2)) + bot_r)
    return "\n".join(box_lines)

def draw_box(text_lines, title="", width=76, box_style="light"):
    """Directly prints a text box layout to the console."""
    print(format_box_string(text_lines, title, width, box_style))

def parse_exam_file(file_path):
    if not os.path.exists(file_path):
        print(f"Error: The file '{file_path}' was not found.")
        return []

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    parsed_questions = []
    current_q = None
    
    q_start_pattern = re.compile(r'^(\d+)\.\s*(.*)')
    opt_pattern = re.compile(r'^[a-eA-E][\.\)\t\s]')
    ans_pattern = re.compile(r'^Answer:\s*(.*)', re.IGNORECASE)

    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            continue
            
        match_q = q_start_pattern.match(cleaned_line)
        
        if match_q and (current_q is None or not current_q['options']):
            if current_q and current_q['question_prompt'] and current_q['options'] and current_q['correct']:
                parsed_questions.append(current_q)
            
            current_q = {
                "number": int(match_q.group(1)),
                "question_prompt": [match_q.group(2).strip()],
                "options": [],
                "correct": []
            }
            continue

        if current_q:
            match_ans = ans_pattern.match(cleaned_line)
            if match_ans:
                raw_ans = match_ans.group(1).replace('✅', '').strip().upper()
                current_q['correct'] = [ans.strip() for ans in raw_ans.split(',') if ans.strip()]
                parsed_questions.append(current_q)
                current_q = None
                continue

            if opt_pattern.match(cleaned_line):
                current_q['options'].append(cleaned_line)
            else:
                if not current_q['options']:
                    current_q['question_prompt'].append(cleaned_line)
                else:
                    current_q['options'][-1] += f" {cleaned_line}"

    if current_q and current_q['question_prompt'] and current_q['options'] and current_q['correct']:
        parsed_questions.append(current_q)

    parsed_questions.sort(key=lambda x: x["number"])
    return parsed_questions

class CheckboxPicker(Picker):
    # Added custom property initialization to handle enforcement flags safely
    def __init__(self, *args, **kwargs):
        self.is_true_multiple = kwargs.pop('is_true_multiple', True)
        super().__init__(*args, **kwargs)

    def get_option_lines(self):
        lines = []
        for index, option in enumerate(self.options):
            if option == "🛑 [EXIT QUIZ]":
                if index == self.index:
                    lines.append(f" 👉  {option}")
                else:
                    lines.append(f"     {option}")
                continue

            # Check raw storage definitions safely
            selected_raw = self.selected_indexes
            if isinstance(selected_raw, dict):
                is_checked = index in selected_raw
            else:
                flat_indices = [i[0] if isinstance(i, (list, tuple)) else i for i in selected_raw]
                is_checked = index in flat_indices
            
            checkbox = "(x)" if is_checked else "( )"

            if index == self.index:
                lines.append(f" 👉 {checkbox} {option}")
            else:
                lines.append(f"    {checkbox} {option}")
        return lines

    # FIXED: Overriding native selection loops instead of registering external callbacks
    def modify_selected_index(self):
        # If it's single choice, clear previous selection values before setting the new one
        if not self.is_true_multiple:
            if isinstance(self.selected_indexes, dict):
                self.selected_indexes.clear()
            else:
                self.selected_indexes = []
                
        # Call the underlying selection registration logic safely
        if hasattr(super(), 'modify_selected_index'):
            super().modify_selected_index()
        elif hasattr(self, 'mark_index'):
            self.mark_index()

def run_exam():
    file_name = "PSS Questions.txt"
    questions = parse_exam_file(file_name)
    
    if not questions:
        print(f"Could not find or parse valid data from '{file_name}'.")
        return

    total_questions = len(questions)
    correct_count = 0
    wrong_count = 0
    box_width = min(get_terminal_width(), 90)
    if box_width < 50: box_width = 50

    for idx, q in enumerate(questions):
        asked_so_far = idx + 1
        remaining = total_questions - asked_so_far
        
        # 1. Create Question Box String
        question_box_str = format_box_string(
            q["question_prompt"], 
            title=f"QUESTION {asked_so_far} OF {total_questions}", 
            width=box_width, 
            box_style="double"
        )
        
        # Clean options list format definitions
        formatted_options_list = []
        for opt in q["options"]:
            opt_match = re.match(r'^([a-eA-E])[\.\)\t\s]+(.*)', opt)
            if opt_match:
                letter = opt_match.group(1).upper()
                text = opt_match.group(2).strip()
                formatted_options_list.append(f"{letter}. {text}")
            else:
                formatted_options_list.append(opt)
        
        # Create Options container string
        options_box_str = format_box_string(
            formatted_options_list, 
            title="AVAILABLE OPTIONS", 
            width=box_width, 
            box_style="light"
        )
        
        menu_items = [opt for opt in formatted_options_list]
        menu_items.append("🛑 [EXIT QUIZ]")
        
        is_multiple = len(q["correct"]) > 1
        
        if is_multiple:
            instruction = f"✨ Multiple Choice! Use [SPACEBAR] to toggle choices, then press [ENTER] to submit:"
        else:
            instruction = f"✨ Single Choice! Use [SPACEBAR] to select your option, then press [ENTER] to submit:"
            
        title_ui = f"{question_box_str}\n{options_box_str}\n{instruction}"
        
        # Instantiating the picker engine using true multiselect backend structures
        picker = CheckboxPicker(
            options=menu_items, 
            title=title_ui, 
            multiselect=True, 
            min_selection_count=1,
            is_true_multiple=is_multiple
        )
        
        # Run the UI thread session safely
        selected_items = picker.start()
        
        if not isinstance(selected_items, list):
            selected_items = [selected_items]
            
        user_answers = []
        quit_triggered = False
        
        for item in selected_items:
            chosen_str = item[0].strip()
            if "EXIT QUIZ" in chosen_str:
                quit_triggered = True
                break
            if chosen_str and chosen_str[1] == '.':
                user_answers.append(chosen_str[0].upper())
                
        if quit_triggered:
            print("\nExiting exam early...")
            display_final_summary(asked_so_far - 1, correct_count, wrong_count, total_questions, box_width)
            sys.exit()

        # Enforce boundary limitations back down to single response elements if needed
        if not is_multiple and len(user_answers) > 1:
            user_answers = [user_answers[-1]]

        is_correct = sorted(user_answers) == sorted(q["correct"])
        
        os.system('cls' if os.name == 'nt' else 'clear')
        print("\n")
        
        # Re-render question layout
        draw_box(q["question_prompt"], title=f"QUESTION {asked_so_far} OF {total_questions}", width=box_width, box_style="double")
        
        # Construct marked result checkboxes inside evaluation containers
        evaluated_options = []
        for opt in q["options"]:
            opt_match = re.match(r'^([a-eA-E])[\.\)\t\s]+(.*)', opt)
            if opt_match:
                letter = opt_match.group(1).upper()
                text = opt_match.group(2).strip()
                
                status_box = "[ ]"
                if letter in user_answers:
                    status_box = "[X]"      
                if letter in q["correct"]:
                    status_box = "[✔]"      
                if letter in user_answers and letter in q["correct"]:
                    status_box = "[✔]"      
                elif letter in user_answers and letter not in q["correct"]:
                    status_box = "[❌]"     
                    
                evaluated_options.append(f"{status_box} {letter}. {text}")
            else:
                evaluated_options.append(opt)
                
        print("\n")
        draw_box(evaluated_options, title="EVALUATION RESULTS", width=box_width, box_style="light")
        
        if is_correct:
            print("\n✨ STATUS: EXCELLENT! CORRECT ANSWER.")
            correct_count += 1
        else:
            print(f"\n❌ STATUS: INCORRECT. Correct answer key: {', '.join(q['correct'])}")
            wrong_count += 1
            
        accuracy_pct = (correct_count / asked_so_far) * 100
        print(f"📊 Stats | Asked: {asked_so_far} | Correct: {correct_count} | Wrong: {wrong_count} | Grade: {accuracy_pct:.2f}% | Remaining: {remaining}")
        
        print("\nPress Enter to load next question...")
        input()

    display_final_summary(total_questions, correct_count, wrong_count, total_questions, box_width)

def display_final_summary(asked, correct, wrong, total, box_width):
    print("\n" + "=" * box_width)
    print("               FINAL EXAM PERFORMANCE REPORT              ")
    print("=" * box_width)
    if asked == 0:
        print("No questions were evaluated.")
    else:
        percentage = (correct / asked) * 100
        summary_lines = [
            f"Total Questions Evaluated : {asked}",
            f"Correct Checkboxes        : {correct}",
            f"Incorrect Checkboxes      : {wrong}",
            f"Final Grade Percentage    : {percentage:.2f}%",
            f"Unfinished Bank Questions : {total - asked}"
        ]
        for line in summary_lines:
            print(f"  {line}")
        print("-" * box_width)
        if percentage >= 80:
            print("  Result Status: PASS 🎉 Splendid job!")
        else:
            print("  Result Status: FAIL ❌ Review your training notes and try again.")
    print("=" * box_width)

if __name__ == "__main__":
    try:
        run_exam()
    except KeyboardInterrupt:
        print("\n\nSession terminated by user command.")