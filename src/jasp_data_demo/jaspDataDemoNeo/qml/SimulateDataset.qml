import QtQuick
import QtQuick.Layouts
import JASP
import JASP.Controls

Form
{
	id: form
	info: qsTr("Generates a synthetic linear dataset as a live analysis-linked workspace tab without requiring an input dataset.")

	Group
	{
		title: qsTr("Dataset Parameters")
		TextField
		{
			name:			"datasetTitle"
			label:			qsTr("Output dataset title")
			defaultValue:	"Simulated Data"
		}
		IntegerField
		{
			name:			"nRows"
			label:			qsTr("Rows (N)")
			defaultValue:	50
			min:			5
			max:			100000
		}
		IntegerField
		{
			name:			"seed"
			label:			qsTr("Random seed")
			defaultValue:	42
			min:			0
			max:			2147483647
		}
	}

	Group
	{
		title: qsTr("Linear Model")
		DoubleField
		{
			name:			"intercept"
			label:			qsTr("Intercept")
			defaultValue:	2.0
			negativeValues:	true
		}
		DoubleField
		{
			name:			"slope"
			label:			qsTr("Slope")
			defaultValue:	1.5
			negativeValues:	true
		}
		DoubleField
		{
			name:			"treatmentEffect"
			label:			qsTr("Treatment effect")
			defaultValue:	0.8
			negativeValues:	true
		}
		DoubleField
		{
			name:			"noiseSd"
			label:			qsTr("Noise SD")
			defaultValue:	1.0
			min:			0.0
		}
	}
}
