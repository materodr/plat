"""Tasks that run away from the window, so it never freezes."""

from PyQt6.QtCore import QObject, QThread, pyqtSignal


class BackgroundTask(QThread):
    """A thread that runs one function (LLFR-00199, LLFR-00208).

    Inputs:
        task: a function without inputs.
        parent: the object that keeps the thread.

    Attributes:
        result: what the function returned, or None.
        error: the exception that it raised, or None.
    """

    def __init__(self, task, parent: QObject) -> None:
        """Keep the function (LLFR-00208).

        Inputs:
            task, parent: see the class.
        Outputs: none.
        """
        super().__init__(parent)
        self.task = task
        self.result = None
        self.error = None

    def run(self) -> None:
        """Run the function in the thread (LLFR-00208).

        Inputs: none.
        Outputs: none.
        """
        try:
            self.result = self.task()
        except Exception as error:  # the window tells the user about it
            self.error = error


class BackgroundRunner(QObject):
    """Run functions in threads and come back to the window (LLFR-00208).

    Inputs:
        parent: the window that uses the results.
    """

    task_ended = pyqtSignal(object, object)

    def __init__(self, parent: QObject) -> None:
        """Bring the results to the thread of the window (LLFR-00208).

        Inputs:
            parent: see the class.
        Outputs: none.
        """
        super().__init__(parent)
        self.task_ended.connect(self.end_task)

    def run_in_background(self, task, when_done) -> None:
        """Run a function without stopping the window (LLFR-00208).

        Inputs:
            task: a function without inputs.
            when_done: called in the window with the result and the
                exception of task, one of which is None.
        Outputs: none.
        """
        thread = BackgroundTask(task, self)
        thread.finished.connect(
            lambda: self.task_ended.emit(thread, when_done))
        thread.start()

    def end_task(self, thread: BackgroundTask, when_done) -> None:
        """Give the result to the window (LLFR-00208).

        Inputs:
            thread: the thread that ended.
            when_done: see run_in_background.
        Outputs: none.
        """
        result, error = thread.result, thread.error
        thread.wait()
        thread.deleteLater()
        when_done(result, error)

    def wait_for_all(self) -> None:
        """Wait for the threads before the app ends (LLFR-00200).

        Inputs: none.
        Outputs: none. The caller closes MATLAB first, which ends the
            tasks that wait for it.
        """
        for thread in self.findChildren(BackgroundTask):
            thread.wait()
