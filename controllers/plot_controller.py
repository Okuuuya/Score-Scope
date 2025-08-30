from models.grade_dataset import GradeDataset

class PlotController:
    """Handles graph updates when a student is selected."""
    def __init__(self, dataset: GradeDataset, plot_panel):
        self.dataset = dataset
        self.plot_panel = plot_panel

    def on_student_selected(self, student_id):
        df = self.dataset.scores_for_student(student_id)
        self.plot_panel.draw_bar(df)
        # TODO: Add support for other graph types

    def refresh_for_student(self, student_id):
        """Re-render plots for currently selected student after data edits."""
        if self.plot_panel is None:
            return
        df = self.dataset.scores_for_student(student_id)
        # Keep current mode on the panel
        if self.plot_panel.mode == 'problems':
            self.plot_panel.draw_bar(df)
        else:
            # stacked uses full df + student df
            self.plot_panel.set_full_dataset(self.dataset.df)
            self.plot_panel.draw_class_stacked(df)
