import tkinter as tk
import time
import pandas as pd
import threading
import random
import string
from datetime import datetime
import json

class FeedbackGenerator:
    @staticmethod
    def generate_feedback(is_correct, correct_word, group):
        if group == 1:
            if is_correct:
                return f"Richtig - {correct_word}"
            else:
                return f"Falsch - korrekt wäre: {correct_word}"
        elif group == 2:
            if is_correct:
                return "✅ Gut gemacht! Deine Antwort war richtig. Weiter so!"
            else:
                return f"🤖 Ups! Das war nicht ganz richtig. Das richtige Wort endet auf: {correct_word}. Du schaffst das!"

class ExperimentController:
    def __init__(self):
        self.participant = None
        self.wordpair_manager = WordPairManager()
        self.ui = UIManager()
        self.logger = None
        self.feedback_loader = ChatbotFeedbackLoader(5)
        self.config = Config()

        pass

    def run(self):
        # Teilnehmer wird direkt erzeugt, ID wird dabei generiert
        self.participant = Participant()

        def gruppe_ausgewaehlt(gruppe):
            print("Gruppe gewählt:", gruppe)
            self.participant.group = gruppe  # Gruppe nachträglich setzen
            self.ui.show_start_screen(self.start_phase_1)

        # ID direkt an UI übergeben
        self.ui.show_group_selection(callback=gruppe_ausgewaehlt, participant_id=self.participant.id)
        self.ui.start()

    def assign_group(self):
        pass
    
    def export_results_to_excel(self):
        if not self.phase_2_results:
            print("⚠️ Keine Ergebnisse vorhanden, Export abgebrochen.")
            return

        df = pd.DataFrame(self.phase_2_results)

        # Optional: Dateiname mit Zeitstempel und Teilnehmer-ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"./results/phase2_results_{self.participant.id}_{timestamp}.xlsx"

        try:
            df.to_excel(filename, index=False)
            print(f"✅ Ergebnisse gespeichert unter: {filename}")
        except Exception as e:
            print("❌ Fehler beim Speichern der Excel-Datei:", e)
            
    def export_phase3_results_to_excel(self):
        if not self.phase_3_results:
            print("⚠️ Keine Phase-3-Ergebnisse vorhanden.")
            return

        df = pd.DataFrame(self.phase_3_results)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"./results/phase3_results_{self.participant.id}_{timestamp}.xlsx"

        try:
            df.to_excel(filename, index=False)
            print(f"📁 Phase-3-Ergebnisse gespeichert unter: {filename}")
        except Exception as e:
            print("❌ Fehler beim Speichern der Excel-Datei für Phase 3:", e)


    def start_phase_1(self):
        wordpairs = self.wordpair_manager.get_wordpair_list()

        def begin_phase_2():
            self.start_phase_2()

        def show_start_screen_for_phase_2():
            self.ui.show_phase_start_screen(phase_number=2, on_start_callback=begin_phase_2, message=f"Jetzt startet die erste Abfrage! Bitte gib die Antworten ein und lies aufmerksam das Feedback und gegebene Korrekturen durch, um die gelernten Wortpaare für später noch einmal zu vertiefen.\n Du hast für das Eingeben der Antworten {self.config.answer_time_limit} Sekunden Zeit. Das Feedback wird dir {self.config.feedback_duration} Sekunden angezeigt. \nSollte dir ein Wort nicht einfallen, gebe bitte 'x' als Antwort ein")

        def show_transition_text_then_phase_2():
            # Zeige Text für 5 Minuten (300 Sekunden)
            self.ui.show_info_screen_from_file(
                filepath="story_1.txt",
                duration_seconds=self.config.story_1_duration,
                on_continue=show_start_screen_for_phase_2
            )

        def after_learning():
            print("Phase 2 beginnt gleich nach Zwischentext")
            show_transition_text_then_phase_2()

        self.ui.show_learning_screen(wordpairs, 
                                     duration_seconds=self.config.learning_phase_duration, 
                                     continue_callback=after_learning)
        self.ui.start()



    def start_phase_2(self):
        random.seed(5)
        self.test_items = self.wordpair_manager.get_wordpair_list_with_options()
        random.shuffle(self.test_items)
        self.test_index = 0
        self.phase_2_results = []
        self.ui.setup_chatbot_ui(self.participant.group)

        def handle_answer(chosen_letter):
            cue, target, options = self.test_items[self.test_index]
            correct_letter = target[-1]
            is_correct = chosen_letter == correct_letter

            feedback = FeedbackGenerator.generate_feedback(is_correct, target, self.participant.group)

            self.phase_2_results.append({
                "participant_id": self.participant.id,
                "group": self.participant.group,
                "cue_word": cue,
                "target_word": target,
                "chosen_letter": chosen_letter,
                "correct_letter": correct_letter,
                "correct": is_correct,
                "options": options
            })

            def continue_after_feedback():
                self.test_index += 1
                if self.test_index < len(self.test_items):
                    show_next()
                else:
                    self.export_results_to_excel()

                    def show_start_screen_for_phase_3():
                        self.ui.show_phase_start_screen(
                            phase_number=3,
                            on_start_callback=self.start_phase_3,
                            message="Es folgt der finale Test. Bitte gib die Antworten wie zuvor ein. Dieses Mal wirst du jedoch kein Feedback erhalten. Sollte dir ein Wort nicht einfallen, gebe bitte 'x' als Antwort ein. Du hast für diese Aufgabe keine Zeitbeschränkung"
                        )

                    def show_info_then_start_screen():
                        self.ui.remove_chatbot_ui()
                        self.ui.show_info_screen_from_file(
                            filepath="story_2.txt",
                            duration_seconds=self.config.story_2_duration,
                            on_continue=show_start_screen_for_phase_3
                        )

                    self.ui.show_phase_end_button("Feedback-Phase abschließen", show_info_then_start_screen)

            # Feedback anzeigen und automatisch nach fester Dauer weitermachen
            if self.participant.group == 2:
                bot_feedback = self.feedback_loader.get_feedback(is_correct, target)
                self.ui.display_feedback_chatbot_auto_advance(
                    message=bot_feedback,
                    display_duration_ms=self.config.feedback_duration * 1000,
                    on_continue=continue_after_feedback
                )
            else:
                self.ui.display_feedback_auto_advance(
                    message=feedback,
                    display_duration_ms=self.config.feedback_duration * 1000,
                    on_continue=continue_after_feedback
                )

        def show_next():
            cue, target, _ = self.test_items[self.test_index]

            # automatische Antwort nach Ablauf
            self.ui.show_test_screen_with_timer(
                cue_word=cue,
                callback=handle_answer,
                timeout_seconds=self.config.answer_time_limit
            )

        show_next()

        
    def start_phase_3(self):
        print("starting phase 3")
        random.seed(5)  # gleicher Seed
        self.test_items_phase3 = self.test_items  # Verwende dieselben Wortpaare wie in Phase 2
        random.shuffle(self.test_items_phase3)
        self.test_index_phase3 = 0
        self.phase_3_results = []

        def handle_answer_phase3(chosen_letter):
            cue, target, options = self.test_items_phase3[self.test_index_phase3]
            correct_letter = target[-1]
            is_correct = chosen_letter == correct_letter

            self.phase_3_results.append({
                "participant_id": self.participant.id,
                "group": self.participant.group,
                "cue_word": cue,
                "target_word": target,
                "chosen_letter": chosen_letter,
                "correct_letter": correct_letter,
                "correct": is_correct,
                "options": options
            })

            self.test_index_phase3 += 1
            if self.test_index_phase3 < len(self.test_items_phase3):
                show_next_phase3()
            else:
                print("✅ Phase 3 abgeschlossen")
                self.export_phase3_results_to_excel()
                self.ui.show_end_screen()  # oder was auch immer zum Abschluss angezeigt wird

        def show_next_phase3():
            cue, target, _ = self.test_items_phase3[self.test_index_phase3]
            self.ui.show_test_screen(cue, handle_answer_phase3)

        show_next_phase3()

    def log_result(self, trial):
        pass

class Participant:
    def __init__(self, participant_id=None, group=None):
        self.id = participant_id or self.generate_random_id()
        self.group = group
        self.responses = []
        self.score = 0
        
    
    def generate_random_id(self):
        digits = ''.join(random.choices(string.digits, k=2))
        letters = ''.join(random.choices(string.ascii_uppercase, k=2))
        return digits + letters
    
    def get_id(self):
        return self.id

    def record_response(self, trial_result):
        pass

    def get_feedback_type(self):
        pass

class Config:
    def __init__(self, path="config.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"⚠️ Fehler beim Laden der Konfiguration: {e}")
            data = {}

        # Standardwerte, falls nicht gesetzt
        self.learning_phase_duration = data.get("learning_phase_duration", 120)
        self.story_1_duration = data.get("story_1_duration", 300)
        self.story_2_duration = data.get("story_2_duration", 300)
        self.answer_time_limit = data.get("answer_time_limit", 10)
        self.feedback_duration = data.get("feedback_duration", 8)  # 🔧 neu


class WordPairManager:
    def __init__(self):
        print("generating wordpair manager")
        self.wordpairs = self.load_wordpairs_from_file("./word_list.csv")
        self.index = 0

    def load_wordpairs_from_file(self, filepath):
        return pd.read_csv(filepath)

    def get_next_wordpair(self):
        wordpair = tuple(self.wordpairs.loc[self.index, ['Wort 1', 'Wort 2']])
        self.index += 1
        return wordpair

    def get_wordpair_list(self):
        # Liste von (cue, target) Paaren
        return list(zip(self.wordpairs['Wort 1'], self.wordpairs['Wort 2']))

    def get_wordpair_list_with_options(self):
        # Gibt Liste von (cue, target, []) zurück – Optionsliste bleibt leer
        return [(cue, target, []) for cue, target in self.get_wordpair_list()]

    def reset(self):
        self.index = 0


class Trial:
    def __init__(self, cue_word, target_word, options):
        self.cue_word = cue_word
        self.target_word = target_word
        self.options = options
        self.correct_letter = target_word[-1]
        self.user_answer = None

    def check_answer(self, user_choice):
        pass

    def get_feedback(self, feedback_type):
        pass


class UIManager:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Lernphase")
        self.root.geometry("600x400")
        self.label = None
        self.continue_button = None 
        print("ui initialized")

    def show_learning_screen(self, wordpairs, duration_seconds, continue_callback):
        # GUI aufräumen
        print("show learning screen")
        for widget in self.root.winfo_children():
            widget.destroy()

        # Wortpaare anzeigen
        display_text = "\n".join([f"{w1} – {w2}" for w1, w2 in wordpairs])
        self.label = tk.Label(self.root, text=display_text, font=("Arial", 14), justify="left")
        self.label.pack(pady=20)

        # Timer starten (nach Ablauf: Liste ausblenden, Button anzeigen)
        def after_duration():
            try:
                self.label.destroy()
                self.show_continue_button(continue_callback)
            except Exception as e:
                print("Fehler in after_duration:", e)

        # Tkinter-safe Variante via after() (GUI bleibt reaktiv)
        self.root.after(duration_seconds * 1000, after_duration)

    def show_continue_button(self, callback):
        if self.continue_button:
            self.continue_button.destroy()

        def on_click():
            self.continue_button.destroy()
            callback()

        self.continue_button = tk.Button(self.root, text="Experiment fortsetzen", font=("Arial", 12), command=on_click)
        self.continue_button.pack(side="bottom", pady=40)

    def setup_chatbot_ui(self, group):
        if group != 2:
            return  # Nur für Gruppe 2

        # Wenn bereits vorhanden, nicht erneut erstellen
        if hasattr(self, "chat_frame") and self.chat_frame and self.chat_frame.winfo_exists():
            return

        # Chat-Rahmen unten zentriert, ohne sichtbare Ränder
        self.chat_frame = tk.Frame(
            self.root,
            bg="white",
            bd=0,
            highlightthickness=0
        )
        self.chat_frame.pack(side="bottom", fill="x", pady=10)

        # Optionaler Titel
        chat_label = tk.Label(
            self.chat_frame,
            text="ChatGPT",
            bg="white",
            font=("Arial", 11, "bold")
        )
        chat_label.pack(anchor="w", padx=20)

        # Textfeld für Nachrichten – mit größerer Schrift und mehr Höhe
        self.chat_text = tk.Text(
            self.chat_frame,
            state="disabled",
            wrap="word",
            bg="#f7f7f7",
            fg="black",
            font=("Arial", 14),   # 👈 Größere Schrift
            height=10,            # 👈 Mehr Platz für Text
            relief="flat",
            bd=0,
            highlightthickness=0
        )
        self.chat_text.pack(padx=20, pady=5, fill="x")

    def show_phase_start_screen(self, phase_number: int, on_start_callback, message=None):
        # Entferne alles vorherige (inkl. Chatfenster etc.)
        for widget in self.root.winfo_children():
            widget.destroy()

        # Standard-Text, falls kein individueller Text übergeben wurde
        if message is None:
            message = f"Bereit für Phase {phase_number}?\n\nWenn du bereit bist, klicke auf den Button unten, um fortzufahren."

        # Info-Text anzeigen
        label = tk.Label(
            self.root,
            text=message,
            font=("Arial", 14),
            wraplength=500,
            justify="center",
            pady=30
        )
        label.pack(pady=40)

        # Start-Button anzeigen
        def start_and_clear():
            # Bildschirm leeren
            for widget in self.root.winfo_children():
                widget.destroy()
            # Starte nächste Phase
            on_start_callback()

        start_button = tk.Button(
            self.root,
            text=f"Phase {phase_number} starten",
            font=("Arial", 14),
            command=start_and_clear
        )
        start_button.pack(pady=20)





    def show_phase_end_button(self, label, on_click):
        self.phase_end_button = tk.Button(
            self.root,
            text=label,
            font=("Arial", 12),
            command=on_click
        )
        self.phase_end_button.pack(pady=20)
        
    def remove_chatbot_ui(self):
        if hasattr(self, "chat_frame") and self.chat_frame:
            self.chat_frame.destroy()
            self.chat_frame = None


    def append_chatbot_message_with_thinking(self, full_message, delay=30, thinking_duration=1000):
        if not hasattr(self, "chat_text") or not self.chat_text.winfo_exists():
            print("⚠️ Chatfenster nicht vorhanden.")
            return

        # Aktivieren zum Schreiben, dann wieder deaktivieren
        self.chat_text.config(state="normal")
        self.chat_text.insert("end", "\n")  # Abstand vor der Nachricht
        self.chat_text.see("end")
        self.chat_text.config(state="disabled")

        # Denkpause, dann Nachricht anzeigen
        self.chat_text.after(
            thinking_duration,
            lambda: self.append_chatbot_message_animated(full_message, delay=delay)
        )


    def show_end_screen(self, message="Vielen Dank für deine Teilnahme am Experiment!"):
        # Entferne ALLE Elemente – auch das Chatfenster, falls vorhanden
        for widget in self.root.winfo_children():
            widget.destroy()

        # Abschlussnachricht zentriert anzeigen
        end_label = tk.Label(
            self.root,
            text=message,
            font=("Arial", 16),
            wraplength=500,
            justify="center",
            pady=30
        )
        end_label.pack(expand=True)

        # Optionale Schließen-Schaltfläche (falls du das möchtest)
        close_button = tk.Button(
            self.root,
            text="Fenster schließen",
            font=("Arial", 12),
            command=self.root.quit
        )
        close_button.pack(pady=10)


    def append_chatbot_message_animated(self, full_message, delay=30):
        if not hasattr(self, "chat_text") or not self.chat_text.winfo_exists():
            print("⚠️ Chatfenster nicht vorhanden.")
            return

        self.chat_text.config(state="normal")

        self.chat_text.insert("end", "\n")  # Neue Zeile für die neue Nachricht
        insert_index = self.chat_text.index("insert")

        def type_char_by_char(i=0):
            if i < len(full_message):
                self.chat_text.insert(insert_index + f"+{i}c", full_message[i])
                self.chat_text.see("end")
                self.chat_text.after(delay, lambda: type_char_by_char(i + 1))
            else:
                self.chat_text.insert("end", "\n")
                self.chat_text.config(state="disabled")

        type_char_by_char()

    def show_group_selection(self, callback, participant_id):
        for widget in self.root.winfo_children():
            widget.destroy()

        id_label = tk.Label(
            self.root,
            text=f"Teilnehmer-ID: {participant_id}",
            font=("Arial", 12),
            fg="gray"
        )
        id_label.pack(pady=(20, 5))

        instruction = tk.Label(
            self.root,
            text="Bitte Experimentalgruppe eingeben (1 oder 2):",
            font=("Arial", 14)
        )
        instruction.pack(pady=10)

        entry = tk.Entry(self.root, font=("Arial", 14), justify="center")
        entry.pack(pady=10)

        error_label = tk.Label(self.root, text="", fg="red", font=("Arial", 10))
        error_label.pack()

        def on_submit():
            eingabe = entry.get().strip()
            if eingabe in ["1", "2"]:
                gruppe = int(eingabe)
                callback(gruppe)
            else:
                error_label.config(text="Bitte nur '1' oder '2' eingeben")

        submit_button = tk.Button(self.root, text="Start", font=("Arial", 12), command=on_submit)
        submit_button.pack(pady=20)


        
    def show_start_screen(self, callback):
        for widget in self.root.winfo_children():
            widget.destroy()

        start_button = tk.Button(
            self.root,
            text="Experiment beginnen",
            font=("Arial", 14),
            width=20,
            height=2,
            command=lambda: callback()
        )
        start_button.pack(expand=True)

    def show_info_screen_from_file(self, filepath, duration_seconds, on_continue):
        # Alle vorhandenen Widgets entfernen (außer ggf. Chatfenster)
        for widget in self.root.winfo_children():
            if widget != getattr(self, "chat_frame", None):  # Chatfenster ggf. erhalten
                widget.destroy()

        # Text aus Datei laden
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                info_text = f.read()
        except Exception as e:
            info_text = f"Fehler beim Laden des Textes: {e}"

        # Rahmen für Text & Scrollbar
        frame = tk.Frame(self.root)
        frame.pack(expand=True, fill="both", padx=20, pady=20)

        # Textfeld (nicht editierbar)
        text_widget = tk.Text(frame, wrap="word", font=("Arial", 14))
        text_widget.insert("1.0", info_text)
        text_widget.config(state="disabled")  # Nur Lesemodus
        text_widget.pack(side="left", fill="both", expand=True)

        # Scrollbar hinzufügen
        scrollbar = tk.Scrollbar(frame, command=text_widget.yview)
        scrollbar.pack(side="right", fill="y")
        text_widget.config(yscrollcommand=scrollbar.set)

        # Nach Ablauf der Zeit automatisch fortsetzen
        self.root.after(duration_seconds * 1000, lambda: self._continue_from_info(on_continue))



    
    def start(self):
        self.root.mainloop()

    def show_test_screen_with_timer(self, cue_word, callback, timeout_seconds=10):
        # Vorherige spezifische Elemente zerstören – NICHT das Chatfenster
        if hasattr(self, "prompt_label") and self.prompt_label:
            self.prompt_label.destroy()
        if hasattr(self, "input_frame") and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, "error_label") and self.error_label:
            self.error_label.destroy()
        if hasattr(self, "feedback_label") and self.feedback_label:
            self.feedback_label.destroy()
        if hasattr(self, "continue_button") and self.continue_button:
            self.continue_button.destroy()

        self.response_submitted = False  # Status für Eingabe
        # Bestehenden Timer abbrechen, wenn vorhanden
        if hasattr(self, "answer_timer_id") and self.answer_timer_id:
            self.root.after_cancel(self.answer_timer_id)
            self.answer_timer_id = None

        # Neue Aufgabe anzeigen
        self.prompt_label = tk.Label(
            self.root,
            text=f"Mit welchem Buchstaben endet das gesuchte Wort zu: {cue_word}?",
            font=("Arial", 16)
        )
        self.prompt_label.pack(pady=30)

        self.input_frame = tk.Frame(self.root)
        self.input_frame.pack()

        self.entry = tk.Entry(self.input_frame, font=("Arial", 14), width=5, justify="center")
        self.entry.pack(side="left", padx=5)

        submit_button = tk.Button(self.input_frame, text="Antwort bestätigen", font=("Arial", 12),
                                command=lambda: self._submit_response(callback))
        submit_button.pack(side="left", padx=5)

        self.error_label = tk.Label(self.root, text="", font=("Arial", 10), fg="red")
        self.error_label.pack()

        # Timeout setzen
        def on_timeout():
            if not self.response_submitted:
                self.response_submitted = True  # schützt vor Mehrfachausführung
                callback("x")

        self.answer_timer_id = self.root.after(timeout_seconds * 1000, on_timeout)



    def display_feedback_chatbot_with_continue_button(self, feedback_text, on_continue, delay_ms=10500):
        # Entferne alle alten Eingabeelemente
        if hasattr(self, 'input_frame') and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, 'error_label') and self.error_label:
            self.error_label.destroy()
        if hasattr(self, 'feedback_label') and self.feedback_label:
            self.feedback_label.destroy()
        if hasattr(self, 'continue_button') and self.continue_button:
            self.continue_button.destroy()

        # Starte Bot-Feedback-Animation (asynchron, darf dauern!)
        self.append_chatbot_message_animated(feedback_text)

        # Zeige den Button NUR nach einem festen Delay (unabhängig von Animation)
        def show_continue():
            self.continue_button = tk.Button(
                self.root,
                text="Weiter",
                font=("Arial", 12),
                command=lambda: self._continue_from_feedback(on_continue)
            )
            # Wichtig: über dem Chatfenster platzieren
            self.continue_button.pack(pady=10, before=self.chat_frame)

        self.root.after(delay_ms, show_continue)


        
    def display_feedback_chatbot_with_continue_button(self, message, on_continue):
        # 1. Eingabefeld und Fehleranzeige entfernen
        if hasattr(self, 'input_frame') and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, 'error_label') and self.error_label:
            self.error_label.destroy()

        # 2. Feedback animiert in Chatfenster anzeigen
        if hasattr(self, 'append_chatbot_message_with_thinking'):
            self.append_chatbot_message_with_thinking(message)

        # 3. Weiter-Button anzeigen
        if hasattr(self, 'chat_continue_button') and self.chat_continue_button:
            self.chat_continue_button.destroy()

        self.chat_continue_button = tk.Button(
            self.root,  # Wichtig: Chat-Button erscheint im Chatfenster
            text="Weiter",
            font=("Arial", 10),
            command=lambda: self._continue_from_feedback(on_continue)
        )
        self.chat_continue_button.pack(pady=(5, 10))
        
    def show_experiment_continue_button(self, callback):
        # Bildschirm leeren – alles entfernen außer ggf. Chatfenster
        for widget in self.root.winfo_children():
            if widget != getattr(self, "chat_frame", None):
                widget.destroy()

        # Button zentriert anzeigen
        self.continue_button = tk.Button(
            self.root,
            text="Experiment fortsetzen",
            font=("Arial", 14),
            command=lambda: self._continue_from_feedback(callback)
        )
        self.continue_button.pack(pady=200)  # weiter unten platzieren


    def _submit_response(self, callback):
        print("submit response aufgerufen")
        if self.response_submitted:
            return  # Doppelte Antwortverarbeitung verhindern

        letter = self.entry.get().strip().lower()
        if letter and len(letter) == 1 and letter.isalpha():
            self.response_submitted = True

            # Timer abbrechen, falls noch aktiv
            if hasattr(self, "answer_timer_id") and self.answer_timer_id:
                self.root.after_cancel(self.answer_timer_id)
                self.answer_timer_id = None

            callback(letter)
        else:
            self.error_label.config(text="Bitte genau einen Buchstaben eingeben.")



    def _continue_from_feedback(self, on_continue):
        if hasattr(self, 'feedback_label') and self.feedback_label:
            self.feedback_label.destroy()
        if hasattr(self, 'continue_button') and self.continue_button:
            self.continue_button.destroy()
        if hasattr(self, 'chat_continue_button') and self.chat_continue_button:
            self.chat_continue_button.destroy()
        on_continue()

    def _continue_from_info(self, callback):
        for widget in self.root.winfo_children():
            if widget != getattr(self, "chat_frame", None):
                widget.destroy()
        callback()
        
    def _start_phase_and_clear(self, callback):
        # Entferne alle Widgets vor dem Phasenstart
        for widget in self.root.winfo_children():
            widget.destroy()
        callback()

    def display_feedback_auto_advance(self, message, on_continue, display_duration_ms=8000):
        # 1. Eingabefeld und Fehleranzeige entfernen
        if hasattr(self, 'input_frame') and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, 'error_label') and self.error_label:
            self.error_label.destroy()

        # 2. Feedbacklabel (vorherige) entfernen
        if hasattr(self, 'feedback_label') and self.feedback_label:
            self.feedback_label.destroy()

        # 3. Feedback anzeigen
        self.feedback_label = tk.Label(
            self.root,
            text=message,
            font=("Arial", 14),
            wraplength=500,
            justify="center",
            fg="black"
        )
        self.feedback_label.pack(pady=20)

        # 4. Automatisch weiterspringen nach fester Zeit
        self.root.after(display_duration_ms, on_continue)


    def show_test_screen(self, cue_word, callback):
        self.response_submitted = False
        # Nur spezifische Elemente zerstören – NICHT das Chatfenster
        if hasattr(self, "prompt_label") and self.prompt_label:
            self.prompt_label.destroy()
        if hasattr(self, "input_frame") and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, "error_label") and self.error_label:
            self.error_label.destroy()
        if hasattr(self, "feedback_label") and self.feedback_label:
            self.feedback_label.destroy()
        if hasattr(self, "continue_button") and self.continue_button:
            self.continue_button.destroy()

        # Neue Aufgabe anzeigen
        self.prompt_label = tk.Label(
            self.root,
            text=f"Mit welchem Buchstaben endet das gesuchte Wort zu: {cue_word}?",
            font=("Arial", 16)
        )
        self.prompt_label.pack(pady=30)

        self.input_frame = tk.Frame(self.root)
        self.input_frame.pack()

        self.entry = tk.Entry(self.input_frame, font=("Arial", 14), width=5, justify="center")
        self.entry.pack(side="left", padx=5)

        submit_button = tk.Button(self.input_frame, text="Antwort bestätigen", font=("Arial", 12),
                              command=lambda: self._submit_response(callback))
        submit_button.pack(side="left", padx=5)

        self.error_label = tk.Label(self.root, text="", font=("Arial", 10), fg="red")
        self.error_label.pack()

    def display_feedback_chatbot_auto_advance(self, message, on_continue, display_duration_ms=8000):
        # 1. Eingabefeld und Fehleranzeige entfernen
        if hasattr(self, 'input_frame') and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, 'error_label') and self.error_label:
            self.error_label.destroy()

        # 2. Weiter-Button (falls noch vorhanden) entfernen
        if hasattr(self, 'chat_continue_button') and self.chat_continue_button:
            self.chat_continue_button.destroy()

        # 3. Feedback anzeigen (animiert, wenn Funktion vorhanden)
        if hasattr(self, 'append_chatbot_message_with_thinking'):
            self.append_chatbot_message_with_thinking(message)
        else:
            # Fallback falls animierte Methode nicht existiert
            self.chat_text.config(state="normal")
            self.chat_text.insert("end", f"\n{message}\n")
            self.chat_text.config(state="disabled")
            self.chat_text.see("end")

        # 4. Automatisch nach definierter Zeit weiterspringen
        self.root.after(display_duration_ms, on_continue)
  


        
    def _continue_from_phase_transition(self, callback):
        print("continuing from phase transition")
        if hasattr(self, "continue_button") and self.continue_button:
            self.continue_button.destroy()
        callback()
        
    def display_feedback_with_continue_button(self, feedback_text, on_continue):
        # Entferne Eingabefeld und vorherigen Button
        if hasattr(self, 'input_frame') and self.input_frame:
            self.input_frame.destroy()
        if hasattr(self, 'error_label') and self.error_label:
            self.error_label.destroy()
        if hasattr(self, 'feedback_label') and self.feedback_label:
            self.feedback_label.destroy()
        if hasattr(self, 'continue_button') and self.continue_button:
            self.continue_button.destroy()

        # Feedback anzeigen
        self.feedback_label = tk.Label(
            self.root,
            text=feedback_text,
            font=("Arial", 14),
            wraplength=500,
            justify="center"
        )
        self.feedback_label.pack(pady=20)

        # Weiter-Button
        self.continue_button = tk.Button(
            self.root,
            text="Weiter",
            font=("Arial", 12),
            command=lambda: self._continue_from_feedback(on_continue)
        )
        self.continue_button.pack(pady=10)

class ChatbotFeedbackLoader:
    def __init__(self, participant_id, filepath="answers.xlsx"):
        self.shuffled_feedback = []  # Kombinierte + geshuffelte Liste mit {"text": ..., "correct": ...}
        self.index = 0
        self.load_and_shuffle_feedback(filepath, participant_id)

    def load_and_shuffle_feedback(self, filepath, participant_id):
        try:
            df = pd.read_excel(filepath)
            positives = df['positives'].dropna().tolist()
            negatives = df['negatives'].dropna().tolist()

            # Kombiniere positives & negatives mit Markierung
            feedback_pool = [{"text": f, "correct": True} for f in positives] + \
                            [{"text": f, "correct": False} for f in negatives]

            # Mit festem Seed mischen
            rnd = random.Random(participant_id)
            rnd.shuffle(feedback_pool)

            self.shuffled_feedback = feedback_pool
        except Exception as e:
            print(f"Fehler beim Laden der Feedback-Datei: {e}")
            self.shuffled_feedback = []

    def get_feedback(self, is_correct, target_word):
        # Suche den nächsten passenden Eintrag
        while self.index < len(self.shuffled_feedback):
            entry = self.shuffled_feedback[self.index]
            self.index += 1
            if entry["correct"] == is_correct:
                text = entry["text"].replace("[]", target_word)
                return text

        # Fallback, falls keine passenden Sätze mehr vorhanden sind
        default = "Gut gemacht!" if is_correct else "Keine Sorge, weiter geht’s!"
        return default.replace("[]", target_word)



class Timer:
    def __init__(self):
        self.start_time = None

    def start(self):
        pass

    def stop(self):
        pass

    def get_elapsed(self):
        pass
    
    
class Logger:
    def __init__(self):
        self.results = []

    def log_trial(self, trial_data):
        pass

    def export_results(self, filepath):
        pass


def main():
    print("main running")
    controller = ExperimentController()
    print("experiment controller finished setup")
    controller.run()

if __name__ == "__main__":
    main()
